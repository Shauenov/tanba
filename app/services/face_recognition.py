import cv2
import numpy as np
from insightface.app import FaceAnalysis
from app.core.logger import logger

class InsightFaceService():
  def __init__(self):
    self.app = FaceAnalysis(providers=['CPUExecutionProvider'])
    self.app.prepare(ctx_id=1)


  def get_face_embedding(self, path: str):
    try:
        img = cv2.imread(path)
        if img is None:
            raise ValueError("cv2.imread failed. Unsupported or corrupted file.")

        faces = self.app.get(img)
        if len(faces) < 1:
            raise ValueError("No faces found")
        elif len(faces) > 1:
            logger.warning("Many faces detected. Returning first")

        logger.warning("Embedding length: %d", len(faces[0].embedding))
        return faces[0].embedding

    except Exception as e:
        logger.error("Error in get_face_embedding: %s", e)
        return None
  
  def compare_faces(emb1, emb2, threshold=0.65):
    """Compare two embeddings using cosine similarity"""
    similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
    return similarity, similarity > threshold