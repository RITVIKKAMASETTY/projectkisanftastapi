from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image
import torch
from torchvision import transforms, models

# ---------- CONFIG ----------
MODEL_PATH = "model.pth"  # saved during training
NUM_CLASSES = 38  # your dataset's class count

# ---------- INITIALIZE APP ----------
app = FastAPI(title="Plant Disease Classifier")

# ---------- DEFINE MODEL ----------
# Must match your training architecture
model = models.resnet18(pretrained=False)
model.fc = torch.nn.Linear(model.fc.in_features, NUM_CLASSES)

# Load weights
model.load_state_dict(torch.load(MODEL_PATH, map_location="cpu"))
model.eval()

# ---------- TRANSFORM ----------
transform = transforms.Compose([
    transforms.Resize((224, 224)),  # same size as training
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],  # Imagenet stats
                         std=[0.229, 0.224, 0.225])
])

# ---------- CLASS LABELS ----------
# Replace with your real class names in correct order
CLASS_NAMES = [
    "Apple Scab", "Apple Black Rot", "Apple Cedar Rust", "Apple Healthy",
    "Blueberry Healthy",
    "Cherry Powdery Mildew", "Cherry Healthy",
    "Corn Cercospora Leaf Spot", "Corn Common Rust", "Corn Northern Leaf Blight", "Corn Healthy",
    "Grape Black Rot", "Grape Esca", "Grape Leaf Blight", "Grape Healthy",
    "Orange Haunglongbing",
    "Peach Bacterial Spot", "Peach Healthy",
    "Pepper Bell Bacterial Spot", "Pepper Bell Healthy",
    "Potato Early Blight", "Potato Late Blight", "Potato Healthy",
    "Raspberry Healthy",
    "Soybean Healthy",
    "Squash Powdery Mildew",
    "Strawberry Leaf Scorch", "Strawberry Healthy",
    "Tomato Bacterial Spot", "Tomato Early Blight", "Tomato Late Blight", "Tomato Leaf Mold",
    "Tomato Septoria Leaf Spot", "Tomato Spider Mites", "Tomato Target Spot",
    "Tomato Mosaic Virus", "Tomato Healthy"
]

# ---------- PREDICTION ENDPOINT ----------
@app.post("/predict/")
async def predict(file: UploadFile = File(...)):
    try:
        # Open image
        image = Image.open(file.file).convert("RGB")

        # Transform
        img_t = transform(image).unsqueeze(0)

        # Prediction
        with torch.no_grad():
            outputs = model(img_t)
            _, predicted = outputs.max(1)
            predicted_class = CLASS_NAMES[predicted.item()]
            confidence = torch.softmax(outputs, dim=1)[0][predicted.item()].item()

        return JSONResponse({
            "predicted_class": predicted_class,
            "confidence": round(confidence, 4)
        })

    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
