# # --- Saving a Face ---
# import numpy as np
#
# from core.database.db import SessionLocal, ReviewQueueModel, KnownFacesModel
# from schemas import DetectedFace
#
#
# def load_db_func() -> dict[str, np.ndarray]:
#   """Queries the SQLite database via SQLAlchemy and returns a dictionary
#
#   mapping each known face name to its 512D numpy embedding array.
#   """
#   session = SessionLocal()
#   known_database = {}
#
#   try:
#     # Query all records from the table
#     records = session.query(KnownFacesModel).all()
#
#     for rec in records:
#       # Deserialize binary BLOB back into a 32-bit float NumPy array
#       known_database.setdefault(rec.name, []).append(
#           rec.get_embedding()
#       )
#
#   except Exception as e:
#     raise Exception(f"Database load error: {str(e)}")
#   finally:
#     # Always close the session to prevent connection leaks
#     session.close()
#
#   return known_database
#
# def save_detected_face_to_db(detected_face, name: str):
#   """Takes a DetectedFace object and saves its embedding and metadata to SQLite."""
#   session = SessionLocal()
#   try:
#     # Convert numpy float32 array to binary bytes for BLOB storage
#     embedding_bytes = detected_face.embedding.astype(np.float32).tobytes()
#
#     # Extract box coordinates [x1, y1, x2, y2]
#     box = detected_face.box
#
#     db_record = StoredFaceModel(
#         name=name,
#         embedding_blob=embedding_bytes,
#         box_x1=int(box[0]),
#         box_y1=int(box[1]),
#         box_x2=int(box[2]),
#         box_y2=int(box[3]),
#     )
#
#     session.add(db_record)
#     session.commit()
#     return db_record.id
#
#   except Exception as e:
#     session.rollback()
#     raise Exception(f"Failed to save face to database: {str(e)}")
#   finally:
#     session.close()
#
# def save_face_sqlalchemy(name: str, feature_vector: np.ndarray):
#   session = SessionLocal()
#   try:
#     # Check if the name already exists, update or create
#     face_record = (
#         session.query(KnownFaceModel)
#         .filter(KnownFaceModel.name == name)
#         .first()
#     )
#
#     if face_record:
#       face_record.set_embedding(feature_vector)
#     else:
#       face_record = KnownFaceModel(name=name)
#       face_record.set_embedding(feature_vector)
#       session.add(face_record)
#
#     session.commit()
#   except Exception as e:
#     session.rollback()
#     raise Exception(f"Error saving face: {e}")
#   finally:
#     session.close()
#
#
# def save_unknown_to_review_queue(face_obj: DetectedFace):
#   """Saves an unrecognized face crop, its embedding, and metadata to SQLite."""
#   session = SessionLocal()
#   try:
#     # Serialize embedding to binary bytes
#     embedding_bytes = face_obj.embedding.astype(np.float32).tobytes()
#     box = face_obj.box
#
#     # Create database record
#     queue_record = ReviewQueueModel(
#         source_image_path=str(face_obj.image_path),
#         embedding_blob=embedding_bytes,
#         box_x1=int(box[0]),
#         box_y1=int(box[1]),
#         box_x2=int(box[2]),
#         box_y2=int(box[3]),
#         is_reviewed=0,
#     )
#
#     session.add(queue_record)
#     session.commit()
#     return queue_record.id
#
#   except Exception as e:
#     session.rollback()
#     raise Exception(f"Failed to save unknown face to queue: {e}")
#   finally:
#     session.close()
#
# import base64
# import cv2
#
#
# def get_pending_review_queue_payload() -> list[dict]:
#   session = SessionLocal()
#   review_payloads = []
#
#   try:
#     records = (
#         session.query(ReviewQueueModel).filter_by(is_reviewed=0).all()
#     )
#
#     for rec in records:
#       # 1. Open the original source image from disk
#       img = cv2.imread(rec.source_image_path)
#       if img is None:
#         continue  # Skip if original image was moved or deleted
#
#       # 2. Dynamically crop using stored coordinates
#       x1, y1, x2, y2 = (
#           max(0, rec.box_x1),
#           max(0, rec.box_y1),
#           rec.box_x2,
#           rec.box_y2,
#       )
#       face_crop = img[y1:y2, x1:x2]
#
#       # 3. Encode crop to JPEG memory buffer
#       success, encoded_img = cv2.imencode(".jpg", face_crop)
#       if not success:
#         continue
#
#       # 4. Convert buffer to Base64 string for Tauri UI
#       b64_string = base64.b64encode(encoded_img).decode("utf-8")
#       data_url = f"data:image/jpeg;base64,{b64_string}"
#
#       review_payloads.append({
#           "queue_id": rec.id,
#           "source_path": rec.source_image_path,
#           "box": [x1, y1, x2, y2],
#           "crop_base64": data_url,
#       })
#
#   finally:
#     session.close()
#
#   return review_payloads