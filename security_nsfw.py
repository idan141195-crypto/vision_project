from PIL import Image
import torch
import torchvision.transforms as transforms
import open_clip

# Load CLIP model
model, _, preprocess = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k')
tokenizer = open_clip.get_tokenizer('ViT-B-32')

# Define NSFW-related prompts
nsfw_prompts = [
    "nude",
    "porn",
    "explicit content",
    "sex",
    "naked",
    "breasts",
    "genitals",
    "NSFW",
    "erotic",
]

nsfw_tokens = tokenizer(nsfw_prompts)

def is_nsfw(image_path, threshold=0.25):
    try:
        image = preprocess(Image.open(image_path).convert("RGB")).unsqueeze(0)
        with torch.no_grad():
            image_features = model.encode_image(image)
            text_features = model.encode_text(nsfw_tokens)

            image_features /= image_features.norm(dim=-1, keepdim=True)
            text_features /= text_features.norm(dim=-1, keepdim=True)

            similarity = (100.0 * image_features @ text_features.T).softmax(dim=-1)
            max_score = similarity.max().item()
            return max_score > threshold
    except Exception as e:
        print(f"[!] Failed to process image {image_path}: {e}")
        return False