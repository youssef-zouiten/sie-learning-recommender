"""SASRec compact de la plateforme (même architecture que le notebook 04, en plus petit).

Entrée : les derniers items positifs de l'étudiant (padding à gauche, 0 = PAD).
Sortie : un score par ressource = produit scalaire entre le dernier état caché et l'embedding de la ressource.
"""
import math

import torch
import torch.nn as nn

DEFAULT_ARCH = dict(d=32, max_len=30, n_layers=1, n_heads=2, dropout=0.2)


class SeqRec(nn.Module):
    def __init__(self, vocab_size, d=32, max_len=30, n_layers=1, n_heads=2, dropout=0.2):
        super().__init__()
        self.max_len, self.n_heads, self.d = max_len, n_heads, d
        self.item_emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos_emb = nn.Embedding(max_len, d)
        nn.init.normal_(self.item_emb.weight, std=0.02)          # même initialisation que le notebook 04
        nn.init.normal_(self.pos_emb.weight, std=0.02)
        with torch.no_grad():
            self.item_emb.weight[0].zero_()
        layer = nn.TransformerEncoderLayer(d, n_heads, 4 * d, dropout, batch_first=True, norm_first=True,
                                           activation="gelu")
        self.encoder = nn.TransformerEncoder(layer, n_layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d)
        self.drop = nn.Dropout(dropout)

    def forward(self, seq):
        L = seq.size(1)
        x = self.drop(self.item_emb(seq) * math.sqrt(self.d) + self.pos_emb(torch.arange(L)[None]))
        # masque causal + padding ; la diagonale reste autorisée pour éviter une ligne vide (NaN)
        allowed = (seq != 0)[:, None, :].expand(-1, L, -1) & torch.ones(L, L, dtype=torch.bool).tril()
        allowed = allowed | torch.eye(L, dtype=torch.bool)
        return self.norm(self.encoder(x, mask=(~allowed).repeat_interleave(self.n_heads, 0)))

    def pad(self, s):
        s = list(s)[-self.max_len:]
        return [0] * (self.max_len - len(s)) + s

    @torch.no_grad()
    def score(self, seqs):
        """Scores de toutes les ressources pour chaque séquence (mode évaluation, sans gradient)."""
        self.eval()
        h = self(torch.tensor([self.pad(s) for s in seqs]))[:, -1]
        return (h @ self.item_emb.weight.T).numpy()
