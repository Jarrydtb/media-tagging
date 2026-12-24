#
# import base64
# from pathlib import Path
#
# import cv2
#
# from core.database.db import (
#     SessionLocal,
#     ReviewQueueModel,
#     KnownFaceModel, StoredFaceModel,
# )
#
#
# def _get_face_image(item: ReviewQueueModel) -> str:
#     """Crop a face from its original image and return a Base64 JPEG."""
#
#     image_path = Path(item.source_image_path)
#
#     if not image_path.is_file():
#         raise FileNotFoundError(
#             f"Source image not found: {image_path}"
#         )
#
#     image = cv2.imread(str(image_path))
#
#     if image is None:
#         raise ValueError(f"Unable to read image: {image_path}")
#
#     height, width = image.shape[:2]
#
#     x1 = max(0, item.box_x1)
#     y1 = max(0, item.box_y1)
#     x2 = min(width, item.box_x2)
#     y2 = min(height, item.box_y2)
#
#     if x2 <= x1 or y2 <= y1:
#         raise ValueError(f"Invalid face bounding box: {item.id}")
#
#     face_crop = image[y1:y2, x1:x2]
#
#     success, encoded = cv2.imencode(".jpg", face_crop)
#
#     if not success:
#         raise ValueError("Failed to encode face image")
#
#     return base64.b64encode(encoded).decode("utf-8")
#
#
# def handle_list_review_queue(
#     params: dict,
#     app_state: dict,
# ) -> dict:
#     """Return pending faces for manual review."""
#
#     limit = max(1, min(int(params.get("limit", 20)), 100))
#     offset = max(0, int(params.get("offset", 0)))
#
#     with SessionLocal() as session:
#         items = (
#             session.query(ReviewQueueModel)
#             .filter(ReviewQueueModel.is_reviewed == 0)
#             .order_by(ReviewQueueModel.id.asc())
#             .offset(offset)
#             .limit(limit)
#             .all()
#         )
#
#         results = []
#
#         for item in items:
#             try:
#                 face_image = _get_face_image(item)
#
#                 results.append({
#                     "id": item.id,
#                     "image": f"data:image/jpeg;base64,{face_image}",
#                     "source_image_path": item.source_image_path,
#                     "bbox": {
#                         "x1": item.box_x1,
#                         "y1": item.box_y1,
#                         "x2": item.box_x2,
#                         "y2": item.box_y2,
#                     },
#                 })
#
#             except (FileNotFoundError, ValueError) as exc:
#                 # Keep the queue entry so the user can investigate it.
#                 results.append({
#                     "id": item.id,
#                     "image": None,
#                     "source_image_path": item.source_image_path,
#                     "error": str(exc),
#                     "bbox": {
#                         "x1": item.box_x1,
#                         "y1": item.box_y1,
#                         "x2": item.box_x2,
#                         "y2": item.box_y2,
#                     },
#                 })
#
#         total = (
#             session.query(ReviewQueueModel)
#             .filter(ReviewQueueModel.is_reviewed == 0)
#             .count()
#         )
#
#         return {
#             "items": results,
#             "total": total,
#             "limit": limit,
#             "offset": offset,
#         }
#
#
# def handle_review_queue_assign(
#     params: dict,
#     app_state: dict,
# ) -> dict:
#     """Assign a name to a pending face and register its embedding."""
#
#     queue_id = params.get("id")
#     name = params.get("name")
#
#     if queue_id is None:
#         raise ValueError("Review queue id is required")
#
#     if not isinstance(name, str) or not name.strip():
#         raise ValueError("A valid name is required")
#
#     name = name.strip()
#
#     with SessionLocal() as session:
#         item = (
#             session.query(ReviewQueueModel)
#             .filter_by(id=queue_id, is_reviewed=0)
#             .with_for_update()
#             .first()
#         )
#
#         if item is None:
#             raise ValueError("Pending review item not found")
#
#         if not name:
#             raise ValueError("Name cannot be empty")
#
#         stored_face = StoredFaceModel(
#             name=name,
#             embedding_blob=item.embedding_blob,
#             box_x1=item.box_x1,
#             box_y1=item.box_y1,
#             box_x2=item.box_x2,
#             box_y2=item.box_y2
#         )
#
#         session.add(stored_face)
#
#         # Mark as reviewed only after successful registration.
#         item.is_reviewed = 1
#
#         session.commit()
#
#         return {
#             "success": True,
#             "id": queue_id,
#             "name": name,
#         }
#
#
# def handle_review_queue_dismiss(
#     params: dict,
#     app_state: dict,
# ) -> dict:
#     """Dismiss a pending face without registering it."""
#
#     queue_id = params.get("id")
#
#     if queue_id is None:
#         raise ValueError("Review queue id is required")
#
#     with SessionLocal() as session:
#         item = (
#             session.query(ReviewQueueModel)
#             .filter_by(id=queue_id, is_reviewed=0)
#             .first()
#         )
#
#         if item is None:
#             raise ValueError("Pending review item not found")
#
#         session.delete(item)
#         session.commit()
#
#         return {
#             "success": True,
#             "id": queue_id,
#         }
