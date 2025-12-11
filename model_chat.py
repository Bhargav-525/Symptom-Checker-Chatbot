import torch
import torch.nn as nn

class RNNModel(nn.Module):
    def __init__(self, input_size, hidden_size, output_size, num_layers):
        super(RNNModel, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        out, (hn, cn) = self.lstm(x)
        # out shape: [batch_size, seq_len, hidden_size] when batch_first=True
        # Take only the last output from the sequence
        out = out[:, -1, :] if out.dim() == 3 else out
        out = self.fc(out)  # Pass through fully connected layer
        return out
