# import os
# import json
# import torch
# import torch.nn as nn
# from torch.utils.data import DataLoader
# from torchvision import datasets, transforms, models
# from tqdm import tqdm
# import os
# # ==== CONFIG ====
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# # Now point to the nested folder where train/ and valid/ exist
# DATA_DIR = os.path.join(BASE_DIR, "New Plant Diseases Dataset(Augmented)", "New Plant Diseases Dataset(Augmented)")

# print("Resolved DATA_DIR:", DATA_DIR)
# print("Expected train path:", os.path.join(DATA_DIR, "train"))
# BATCH_SIZE = 32
# NUM_EPOCHS = 1
# LEARNING_RATE = 0.001
# MODEL_PATH = "model.pth"
# CLASS_IDX_PATH = "class_indices.json"
# DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# # ==== TRANSFORMS ====
# train_transforms = transforms.Compose([
#     transforms.Resize((224, 224)),
#     transforms.RandomHorizontalFlip(),
#     transforms.ToTensor(),
#     transforms.Normalize([0.485, 0.456, 0.406],
#                          [0.229, 0.224, 0.225])
# ])

# val_transforms = transforms.Compose([
#     transforms.Resize((224, 224)),
#     transforms.ToTensor(),
#     transforms.Normalize([0.485, 0.456, 0.406],
#                          [0.229, 0.224, 0.225])
# ])

# # ==== DATASETS ====
# train_dataset = datasets.ImageFolder(os.path.join(DATA_DIR, "train"), transform=train_transforms)
# val_dataset = datasets.ImageFolder(os.path.join(DATA_DIR, "valid"), transform=val_transforms)

# train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
# val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)

# # ==== CLASS INDEX MAPPING ====
# idx_to_class = {v: k for k, v in train_dataset.class_to_idx.items()}
# with open(CLASS_IDX_PATH, "w") as f:
#     json.dump(idx_to_class, f)

# # ==== MODEL ====
# model = models.resnet18(pretrained=True)
# num_ftrs = model.fc.in_features
# model.fc = nn.Linear(num_ftrs, len(train_dataset.classes))
# model = model.to(DEVICE)

# criterion = nn.CrossEntropyLoss()
# optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)

# # ==== TRAINING LOOP ====
# for epoch in range(NUM_EPOCHS):
#     model.train()
#     running_loss = 0.0
#     for inputs, labels in tqdm(train_loader, desc=f"Epoch {epoch+1}/{NUM_EPOCHS}"):
#         inputs, labels = inputs.to(DEVICE), labels.to(DEVICE)

#         optimizer.zero_grad()
#         outputs = model(inputs)
#         loss = criterion(outputs, labels)
#         loss.backward()
#         optimizer.step()

#         running_loss += loss.item()

#     print(f"Epoch [{epoch+1}], Loss: {running_loss / len(train_loader):.4f}")

#     # ==== VALIDATION ====
#     model.eval()
#     correct = 0
#     total = 0
#     with torch.no_grad():
#         for inputs, labels in val_loader:
#             inputs, labels = inputs.to(DEVICE), labels.to(DEVICE)
#             outputs = model(inputs)
#             _, predicted = torch.max(outputs, 1)
#             total += labels.size(0)
#             correct += (predicted == labels).sum().item()

#     acc = 100 * correct / total
#     print(f"Validation Accuracy: {acc:.2f}%")

# # ==== SAVE MODEL ====
# torch.save(model, MODEL_PATH)
# print(f"Model saved to {MODEL_PATH}")
# print(f"Class indices saved to {CLASS_IDX_PATH}")
import os
import json
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from tqdm import tqdm

# ==== CONFIG ====
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Path where train/ and valid/ exist
DATA_DIR = os.path.join(BASE_DIR, "New Plant Diseases Dataset(Augmented)", "New Plant Diseases Dataset(Augmented)")

print("Resolved DATA_DIR:", DATA_DIR)
print("Expected train path:", os.path.join(DATA_DIR, "train"))

BATCH_SIZE = 32
NUM_EPOCHS = 1
LEARNING_RATE = 0.001
MODEL_PATH = "model.pth"  # will now store only weights
CLASS_IDX_PATH = "class_indices.json"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ==== TRANSFORMS ====
train_transforms = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406],
                         [0.229, 0.224, 0.225])
])

val_transforms = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406],
                         [0.229, 0.224, 0.225])
])

# ==== DATASETS ====
train_dataset = datasets.ImageFolder(os.path.join(DATA_DIR, "train"), transform=train_transforms)
val_dataset = datasets.ImageFolder(os.path.join(DATA_DIR, "valid"), transform=val_transforms)

train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)

# ==== CLASS INDEX MAPPING ====
idx_to_class = {v: k for k, v in train_dataset.class_to_idx.items()}
with open(CLASS_IDX_PATH, "w") as f:
    json.dump(idx_to_class, f)

# ==== MODEL ====
model = models.resnet18(pretrained=True)
num_ftrs = model.fc.in_features
model.fc = nn.Linear(num_ftrs, len(train_dataset.classes))
model = model.to(DEVICE)

criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)

# ==== TRAINING LOOP ====
for epoch in range(NUM_EPOCHS):
    model.train()
    running_loss = 0.0
    for inputs, labels in tqdm(train_loader, desc=f"Epoch {epoch+1}/{NUM_EPOCHS}"):
        inputs, labels = inputs.to(DEVICE), labels.to(DEVICE)

        optimizer.zero_grad()
        outputs = model(inputs)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item()

    print(f"Epoch [{epoch+1}], Loss: {running_loss / len(train_loader):.4f}")

    # ==== VALIDATION ====
    model.eval()
    correct = 0
    total = 0
    with torch.no_grad():
        for inputs, labels in val_loader:
            inputs, labels = inputs.to(DEVICE), labels.to(DEVICE)
            outputs = model(inputs)
            _, predicted = torch.max(outputs, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()

    acc = 100 * correct / total
    print(f"Validation Accuracy: {acc:.2f}%")

# ==== SAVE MODEL (SAFE WAY) ====
torch.save(model.state_dict(), MODEL_PATH)  # save only weights
print(f"Model weights saved to {MODEL_PATH}")
print(f"Class indices saved to {CLASS_IDX_PATH}")
