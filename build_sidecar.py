import os
import subprocess
import sys
import PyInstaller.__main__
from pathlib import Path
import insightface.data

def get_target_triple():
  """Asks rustc for the host target triple so Tauri can recognize the sidecar."""
  try:
    result = subprocess.run(
        ["rustc", "--print", "host-tuple"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()
  except Exception as e:
    print(
        "Error: Could not determine target triple via rustc. Is Rust"
        f" installed? Details: {e}"
    )
    sys.exit(1)


def build():
  target_triple = get_target_triple()
  extension = ".exe" if os.name == "nt" else ""

  base_name = "python-sidecar"
  final_binary_name = f"{base_name}-{target_triple}{extension}"

  output_dir = os.path.abspath("src-tauri/binaries")
  os.makedirs(output_dir, exist_ok=True)

  print(f"Building sidecar for target: {target_triple}...")

  insightface_objects = (
          Path(insightface.data.__file__).parent / "objects"
  )

  # PyInstaller configuration arguments
  pyinstaller_args = [
      "python-sidecar/main.py",  # Your entry point script
      f"--name={base_name}",
      "--onefile",  # Bundle everything into a single executable
      "--clean",
      # Critical data and hidden imports for AI/CV libraries
      "--collect-all=insightface",
      "--collect-all=onnxruntime",
      "--collect-all=cv2",
      "--collect-all=sqlalchemy",
      "--hidden-import=sqlite3",
      "--hidden-import=numpy",
      "--collect-all=pillow_heif",
      "--collect-all=PIL",
      f"--add-data={insightface_objects};objects",
  ]

  # Run PyInstaller programmatically
  PyInstaller.__main__.run(pyinstaller_args)

  # PyInstaller outputs to 'dist/' by default
  dist_path = os.path.abspath(f"dist/{base_name}{extension}")
  destination_path = os.path.join(output_dir, final_binary_name)

  if os.path.exists(dist_path):
    if os.path.exists(destination_path):
      os.remove(destination_path)
    os.rename(dist_path, destination_path)
    print(f"Success! Sidecar placed at: {destination_path}")
  else:
    print(f"Error: Expected PyInstaller output not found at {dist_path}")
    sys.exit(1)


if __name__ == "__main__":
  build()