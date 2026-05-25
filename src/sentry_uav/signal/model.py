"""SIGNAL (SIGNAture-driven Linear forecaster), deterministic leg of SENTRY.

Sequence-to-sequence Transformer encoder that predicts the four bounding box
parameters (cx, cy, w, h) over a fixed window of 60 frames. The forward
returns the predicted sequence aligned with the input window; downstream code
uses the last token as the prediction at t+T for the deterministic IoU
acceptance metric reported in the SENTRY paper.

The architecture and tensor shapes are identical to the version trained in
intentformer/teste_visual/SIGNAL.py and used to produce the public checkpoint
ciou_l1.pt. Do not change defaults, otherwise the published checkpoint will
not load.
"""

import torch
import torch.nn as nn


class SIGNAL(nn.Module):
    def __init__(
        self,
        input_dim=4,
        d_model=256,
        nhead=8,
        num_layers=4,
        dim_feedforward=512,
    ):
        super().__init__()
        self.input_proj = nn.Linear(input_dim, d_model)
        self.pos_encoding = PositionalEncoding(d_model)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model, nhead, dim_feedforward, batch_first=True
        )
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers)

        self.head = nn.Linear(d_model, 4)

    def forward(self, x):  # x: [batch, 60, input_dim]
        x = self.input_proj(x)        # [batch, 60, d_model]
        x = self.pos_encoding(x)      # [batch, 60, d_model]
        x = self.encoder(x)           # [batch, 60, d_model]
        out = self.head(x)            # [batch, 60, 4]
        return out


class PositionalEncoding(nn.Module):
    def __init__(self, d_model, max_len=5000):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() *
                             (-torch.log(torch.tensor(10000.0)) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.pe = pe.unsqueeze(0)  # [1, max_len, d_model]

    def forward(self, x):
        return x + self.pe[:, :x.size(1)].to(x.device)
