"""Make SkinTokens run on Windows without the flash-attn package (no Windows build for the GeForce 50-series).

Replaces the flash_attn fallback imports with PyTorch's own scaled_dot_product_attention and
switches the Qwen3 transformer to attn_implementation="sdpa". Keeps a .orig copy of each file.
Run once from the SkinTokens folder: .venv\\Scripts\\python.exe skintokens_windows_patch.py
"""
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))

OLD_FALLBACK = """    from flash_attn.flash_attn_interface import flash_attn_func as _flash_attn_func
    def flash_attn_func(*args, **kwargs):
        res = _flash_attn_func(*args, **kwargs)
        return res, None"""

NEW_FALLBACK = """    import torch.nn.functional as _F
    def flash_attn_func(q, k, v, *args, **kwargs):
        # (B, L, H, D) in and out, like flash_attn; PyTorch SDPA wants (B, H, L, D)
        q, k, v = (t.transpose(1, 2) for t in (q, k, v))
        if q.shape[1] != k.shape[1]:
            r = q.shape[1] // k.shape[1]
            k = k.repeat_interleave(r, dim=1)
            v = v.repeat_interleave(r, dim=1)
        out = _F.scaled_dot_product_attention(q, k, v, is_causal=bool(kwargs.get("causal", False)))
        return out.transpose(1, 2), None"""

EDITS = {
    "src/model/skin_vae_model.py": [(OLD_FALLBACK, NEW_FALLBACK)],
    "src/model/tokenrig.py": [
        (OLD_FALLBACK, NEW_FALLBACK),
        ('attn_implementation="flash_attention_2"', 'attn_implementation="sdpa"'),
    ],
    "src/server/spec.py": [('_attn_implementation="flash_attention_2"', '_attn_implementation="sdpa"')],
}

for rel, pairs in EDITS.items():
    path = os.path.join(ROOT, rel)
    orig = path + ".orig"
    if not os.path.exists(orig):
        shutil.copy2(path, orig)
    with open(orig, encoding="utf-8") as f:
        text = f.read()
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"{rel}: expected the text once, found {text.count(old)}: {old[:60]!r}")
        text = text.replace(old, new)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("patched", rel)
