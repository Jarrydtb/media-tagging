# Media Tagging

## Purpose
A cross-platform desktop application for identifying people across local image collections using facial 
recognition. Users can build a local library of known people by assigning detected faces to identities. Subsequent 
scans use these registered face references to automatically recognise previously identified people and suggest matches 
for review.

## Overview

- **Non-destructive local scanning:** Submit directory paths from the desktop UI to start background `scan.start` jobs and track task lifecycle state until completion.
- **In-memory CV and thumbnails:** Decode files, video frames, and BLOBs straight into `numpy.ndarray` buffers via `cv2` (`imdecode` / `VideoCapture`) and return base64 thumbnails on the fly with zero temporary disk files.
- **Face indexing & review queue:** Extract embeddings with InsightFace, persist metadata and vectors in SQLite, and inspect or assign unassigned faces with re-check support.
- **Session-persistent desktop shell:** Keep client-side navigation inside Angular Router (`routerLink` / `routerLinkActive`) so the WebView does not reload and root-scoped session state survives route changes.

## Technologies
- Tauri v2
- Angular (Standalone components + signals)
- Python JSON-RPC 2.0 sidecar + (OpenCV, Insight, and SQLite)

## Architectural Design
There are 3 main components to the backend application.

| Operation        | Description                                                 |
|------------------|-------------------------------------------------------------|
| Face Detection   | Locate faces in images and extract the embeddings for each. |
| Face Recognition | Compare embedding against registerd face references.        |
| Face Review      | Allow the user to confirm, reject, or assign identities     |

## What this is and what this is not: 
This project is intended to be an application that allows users to find people in videos and images. 
This project is not to be an image store or image viewer/browswer like pinterest or netflix.


## How it works
1. Start from an empty state (no saved people or pending queue items).
2. Select a directory of images to scan.
3. Run the initial scan:
   1. Iterate over each image in memory and detect all faces.
   2. Generate embeddings and run facial recognition on each 
   3. Return all detections as scan results.
   4. Save the results to the `review_queue` database table.
   5. Return the list of detected faces and any suggested matches.
4. Review the scan results showing detected faces and optional matches per image.
5. Navigate to the **Review** page to manage each detected face:
    1. If a suggested match exists, **accept** the suggestion, **assign** a different existing person, or **create** a new person (auto-assigned).
    2. If no match exists, **assign** an existing person or **create** a new person (auto-assigned).
6. If unknown faces remain after assigning names, trigger a **Re-check**:
    1. Load updated face references from the database.
    2. Iterate over all unreviewed unknown faces in `review_queue`.
    3. Re-run facial recognition against the updated people records.
    4. Return the updated list to the UI.
7. Repeat step 5 until finished.
8. Manage existing people and their assigned faces in the **People** tab.
9. Return to step 2 to scan new images using the updated people database.

```mermaid
flowchart TD
    Start(["Empty State<br/>(no people / empty queue)"]) --> PickDir["Select Image Directory<br/>(Angular UI -> scan.start)"]
    PickDir --> ScanLoop["Initial Scan Loop<br/>(for each image file)"]

    subgraph Scan["Python Sidecar: Initial Scan"]
        ScanLoop --> Detect["cv2 decode -> InsightFace<br/>detect all faces"]
        Detect --> Match["Run recognition /<br/>embedding lookup"]
        Match --> SaveQueue[("SQLite: review_queue<br/>(face, bbox/embedding, match?)")]
        SaveQueue --> ReturnFaces["Return detected faces<br/>& optional matches"]
    end

    ReturnFaces --> ScanResults["Scan Results View<br/>faces + matches per file"]
    ScanResults --> NavReview["Navigate to Review Page<br/>(routerLink, JobService kept)"]

    subgraph Review["Review & Assignment Loop"]
        NavReview --> HasMatch{"Suggested match<br/>exists?"}
        HasMatch -->|"Yes (accept enabled)"| ReviewChoice{"User action"}
        HasMatch -->|"No (accept disabled)"| ReviewChoice

        ReviewChoice -->|"Accept suggestion"| AcceptMatch["Confirm suggested match"]
        ReviewChoice -->|"Assign existing"| AssignExisting["Select & assign existing person"]
        ReviewChoice -->|"Create new"| CreateAssign["Create person & auto-assign"]

        AcceptMatch --> PersistAssign[("SQLite: people &<br/>embeddings updated")]
        AssignExisting --> PersistAssign
        CreateAssign --> PersistAssign
        PersistAssign --> AnyUnknown{"Unreviewed unknown<br/>faces remain?"}
    end

    AnyUnknown -->|Yes, user clicks Re-check| Rescan["Rescan Queue (rescan.start)<br/>load updated face refs"]
    subgraph Recheck["Python Sidecar: Re-check"]
        Rescan --> LoadUnknown[("Read unreviewed unknowns<br/>from review_queue")]
        LoadUnknown --> RetryRecog["Re-run recognition<br/>against updated people"]
        RetryRecog --> UpdateQueue[("Update review_queue<br/>matches & return list")]
    end
    UpdateQueue --> NavReview

    AnyUnknown -->|No / Done| PeopleTab["People Tab<br/>review existing people & faces"]
    PeopleTab --> PickDir

```

## Database Diagram
```mermaid
erDiagram

    KnownFacesModel ||--o{ FaceReferenceModel : "has up to 2 refs"
    KnownFacesModel ||--o{ ReviewQueueModel : "assigned_to"
    KnownFacesModel ||--o{ ReviewQueueModel : "rejected_person_id"

    ReviewQueueModel {
        INT id PK
        STRING(36) job_id
        INT suggested_person_id FK
        INT rejected_person_id FK
        STRING(1024) source_path
        STRING(128) frame_hash
        STRING(128) box_hash
        BLOB thumbnail_blob
        BLOB embedding_blob
        BLOB box
        FLOAT best_similarity
        INT is_reviewed
        INT is_ignored
        DATETIME created_at
        DATETIME reviewed_at
    }

    KnownFacesModel {
        INT id PK
        STRING name
        DATETIME created_at
    }

    FaceReferenceModel {
        INT id PK
        INT person_id FK
        BLOB embedding_blob
        BLOB thumbnail_blob
        STRING(32) pose_tag
        DATETIME created_at
    }
```

## How to build and use.
### Build python sidecar
First navigate inside the python sidecar directory and install the python packages.
```bash
$ cd python-sidecar/
$ uv sync
```
Then navigate back to root to run the pyinstaller compiler script.
```bash
$ cd ..
$ python ./build_sidecar.py
```
This will build the python sidecar application and place the executable in:
```bash
src-tauri/binaries/
```
### Start Tauri UI
To start the tauri app in dev mode that enables file watching: 
```bash
# From project root:
$ npm run tauri dev
```
To build the project, make sure the python sidecar is compiled and build already, then:
```bash
npm run tauri build
```

## Future Work
- [ ] Improve memory efficiency of operations
- [ ] Add video support
- [ ] Refactor for cleaner code + readability
- [ ] Add docstrings and comments
- [ ] Improve frontend UI
- [ ] Add better error handling and error response over JSON-RPC
- [ ] Improve logging + rotational with limits