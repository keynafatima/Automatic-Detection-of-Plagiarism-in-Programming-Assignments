"""Encoder Siamese CodeBERT (bobot hasil fine-tuning notebook 03).

File .safetensors berisi bobot RobertaModel saja; config & tokenizer
diambil dari microsoft/codebert-base (tokenizer tidak berubah saat training).
"""
import torch
import torch.nn.functional as F
from safetensors.torch import load_file
from transformers import AutoConfig, AutoModel, AutoTokenizer

BASE_MODEL = "microsoft/codebert-base"
MAX_LENGTH = 512


def pick_device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def _from_hub(loader, name):
    """Pakai cache lokal dulu supaya start tidak menunggu koneksi ke Hugging Face."""
    try:
        return loader(name, local_files_only=True)
    except Exception:
        print("Mengunduh config/tokenizer CodeBERT dari Hugging Face (sekali saja)...", flush=True)
        return loader(name)


class CodeEncoder:
    def __init__(self, weights_path: str, device: torch.device | None = None):
        self.device = device or pick_device()
        self.tokenizer = _from_hub(AutoTokenizer.from_pretrained, BASE_MODEL)
        self.tokenizer.model_max_length = 10**9  # pemotongan per 512 token dilakukan sendiri di embed()
        model = AutoModel.from_config(_from_hub(AutoConfig.from_pretrained, BASE_MODEL), add_pooling_layer=False)
        state = load_file(weights_path)
        state = {k: v for k, v in state.items() if not k.startswith("pooler.")}
        missing, unexpected = model.load_state_dict(state, strict=False)
        missing = [k for k in missing if not k.startswith("pooler.")]
        if missing or unexpected:
            raise RuntimeError(f"Bobot model tidak cocok. missing={missing[:5]} unexpected={unexpected[:5]}")
        self.model = model.to(self.device).eval()

    @torch.no_grad()
    def _embed_windows(self, windows: list[list[int]], batch_size: int = 16) -> torch.Tensor:
        cls, sep, pad = self.tokenizer.cls_token_id, self.tokenizer.sep_token_id, self.tokenizer.pad_token_id
        out = []
        for i in range(0, len(windows), batch_size):
            batch = [[cls] + w + [sep] for w in windows[i:i + batch_size]]
            width = max(len(b) for b in batch)
            ids = torch.full((len(batch), width), pad, dtype=torch.long)
            mask = torch.zeros((len(batch), width), dtype=torch.long)
            for j, b in enumerate(batch):
                ids[j, :len(b)] = torch.tensor(b)
                mask[j, :len(b)] = 1
            ids, mask = ids.to(self.device), mask.to(self.device)
            hidden = self.model(input_ids=ids, attention_mask=mask).last_hidden_state
            m = mask.unsqueeze(-1).float()
            emb = (hidden * m).sum(1) / m.sum(1).clamp(min=1e-9)
            out.append(F.normalize(emb, p=2, dim=1).float().cpu())
        return torch.cat(out) if out else torch.empty(0, 768)

    def embed(self, texts: list[str]) -> torch.Tensor:
        """Satu embedding per teks. Teks > 512 token dipecah per jendela lalu dirata-rata."""
        body = MAX_LENGTH - 2
        windows, owner = [], []
        for idx, text in enumerate(texts):
            ids = self.tokenizer(text, add_special_tokens=False)["input_ids"] or [self.tokenizer.unk_token_id]
            for s in range(0, len(ids), body):
                windows.append(ids[s:s + body])
                owner.append(idx)
        win_emb = self._embed_windows(windows)
        result = torch.zeros(len(texts), win_emb.shape[1])
        counts = torch.zeros(len(texts), 1)
        for w, idx in enumerate(owner):
            result[idx] += win_emb[w]
            counts[idx] += 1
        return F.normalize(result / counts.clamp(min=1), p=2, dim=1)
