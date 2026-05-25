"""PROBE (PRObabilistic Bivariate Ellipse), probabilistic leg of SENTRY.

Input:  [batch, 60, 4], normalized bbox history (cx, cy, w, h).
Output: [batch, 5] tensors mu_x, mu_y, sigma_x, sigma_y, rho at a single
        future point t+T = t+30 frames (1 s at 30 FPS).

Width and height at t+T are inherited from the latest YOLO detection at
runtime; PROBE only predicts the future centroid distribution.

Parameterization:
  sigma_x = exp(s_x), sigma_y = exp(s_y)  to keep positivity without clipping
  rho     = tanh(r)                       to keep correlation in (-1, 1)

Backbone is the same Transformer encoder used by SIGNAL (d_model=256, 4
layers, 8 heads). Class was previously named BayesianEllipseForecaster in the
research repository; renamed to PROBE for the public release. The published
checkpoint loads unchanged because the state dict keys are identical.
"""

import torch
import torch.nn as nn


class PROBE(nn.Module):
    def __init__(
        self,
        input_dim=4,
        d_model=256,
        nhead=8,
        num_layers=4,
        dim_feedforward=512,
        dropout=0.0,
    ):
        super().__init__()
        self.input_proj = nn.Linear(input_dim, d_model)
        self.pos_encoding = PositionalEncoding(d_model)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model, nhead, dim_feedforward, dropout=dropout, batch_first=True
        )
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers)

        self.head = nn.Linear(d_model, 5)  # mu_x, mu_y, s_x, s_y, r

    def forward(self, x):  # x: [batch, 60, 4]
        h = self.input_proj(x)         # [batch, 60, d_model]
        h = self.pos_encoding(h)       # [batch, 60, d_model]
        h = self.encoder(h)            # [batch, 60, d_model]
        h = h[:, -1, :]                # [batch, d_model]
        out = self.head(h)             # [batch, 5]

        mu_x   = out[:, 0]
        mu_y   = out[:, 1]
        sig_x  = torch.exp(out[:, 2])
        sig_y  = torch.exp(out[:, 3])
        rho    = torch.tanh(out[:, 4])

        return mu_x, mu_y, sig_x, sig_y, rho


class PositionalEncoding(nn.Module):
    def __init__(self, d_model, max_len=5000):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(
            torch.arange(0, d_model, 2).float()
            * (-torch.log(torch.tensor(10000.0)) / d_model)
        )
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        self.pe = pe.unsqueeze(0)  # [1, max_len, d_model]

    def forward(self, x):
        return x + self.pe[:, : x.size(1)].to(x.device)
