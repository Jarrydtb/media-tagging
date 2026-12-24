# from typing import List
# from sqlalchemy import select, func, outerjoin
# from core.database.db import SessionLocal, StoredFaceModel, ReviewQueueModel
# from schemas import FacesGrouped
# from core.utils import crop_to_base64
#
#
# def handle_list_faces(
#     params: dict,
#     app_state: dict,
# ) -> List[FacesGrouped]:
#
#     with SessionLocal() as session:
#         subq = (
#             select(
#                 StoredFaceModel.id.label("id"),
#                 StoredFaceModel.name.label("name"),
#                 StoredFaceModel.embedding_blob.label("embedding_blob"),
#                 func.count().over(partition_by=StoredFaceModel.name).label("count"),
#                 func.row_number()
#                 .over(
#                     partition_by=StoredFaceModel.name,
#                     order_by=StoredFaceModel.id.asc(),
#                 )
#                 .label("row_num"),
#             )
#         ).subquery()
#
#         stmt = (
#             select(
#                 subq.c.id,
#                 subq.c.name,
#                 subq.c.count,
#                 ReviewQueueModel.source_image_path,
#                 ReviewQueueModel.box_x1.label("rq_x1"),
#                 ReviewQueueModel.box_y1.label("rq_y1"),
#                 ReviewQueueModel.box_x2.label("rq_x2"),
#                 ReviewQueueModel.box_y2.label("rq_y2"),
#             )
#             .select_from(
#                 outerjoin(
#                     subq,
#                     ReviewQueueModel,
#                     subq.c.embedding_blob == ReviewQueueModel.embedding_blob,
#                 )
#             )
#             .where(subq.c.row_num == 1)
#             .order_by(subq.c.name.asc())
#         )
#
#         rows = session.execute(stmt).all()
#         results: list[FacesGrouped] = []
#         for row in rows:
#             cover_str = ""
#             if row.source_image_path:
#                 # Generate your cropped image string here using row.source_image_path and rq_x1..rq_y2
#                 cover_str = crop_to_base64(
#                     row.source_image_path,
#                     [row.rq_x1, row.rq_y1, row.rq_x2, row.rq_y2,]
#                 )
#             results.append(
#                 FacesGrouped(
#                     id=str(row.id),
#                     name=row.name,
#                     cover_image=cover_str,
#                     count=row.count,
#                 )
#             )
#
#         return results
#
