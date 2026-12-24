# import json
# import logging
# from pathlib import Path
# from typing import List
#
# from schemas import DetectedFace
#
#
# def process_image(image_path: Path) -> List[DetectedFace] | None:
#     review_queue = []
#     faces = detect_faces(image_path)
#
#     if faces is None:
#         return None
#
#     for face in faces:
#
#         if face is None:
#             continue
#
#         recognised = recognise_face(face.embedding, threshold=0.45)
#         if recognised is None:
#             review_queue.append(face)
#         else:
#             logging.info("Recognised: " + json.dumps(recognised))
#
#     return review_queue
#
# def handle_scan_directory(params: dict, app_state: dict) -> dict:
#     review_queue = []
#     directory_path = params.get("directory_path")
#
#     if not directory_path:
#         raise ValueError("directory_path is required")
#
#     path = Path(directory_path)
#
#     if path.is_dir():
#         for i in path.iterdir():
#             if i.is_file():
#                 unknowns = process_image(i)
#                 if unknowns is not None:
#                     review_queue.extend(unknowns)
#
#     elif path.is_file():
#         unknowns = process_image(path)
#         if unknowns is not None:
#             review_queue.extend(unknowns)
#
#     if len(review_queue) > 0:
#         for i in review_queue:
#             save_unknown_to_review_queue(face_obj=i)
#
#     return {}