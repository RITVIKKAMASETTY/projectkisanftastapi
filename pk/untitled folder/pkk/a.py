import torch
import torchvision.models as models

MODEL_PATH = "model.pth"

# Allowlist ResNet class
torch.serialization.add_safe_globals([models.resnet.ResNet])

model = torch.load(MODEL_PATH, map_location=torch.device("cpu"), weights_only=False)
model.eval()
