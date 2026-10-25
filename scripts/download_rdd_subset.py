"""
Download Real RDD2022 Dataset Subset
Downloads real road damage images (longitudinal cracks, transverse cracks, alligator cracks, potholes)
and their matching YOLO annotations from the public RDD2022 mirror on Hugging Face.
"""

import os
import sys
from pathlib import Path
from huggingface_hub import HfApi, hf_hub_download

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def download_rdd_subset(num_train: int = 50, num_val: int = 15):
    api = HfApi()
    repo_id = "dronefreak/RDD2022"

    dest_train_imgs = PROJECT_ROOT / "data" / "rdd2022_yolo" / "images" / "train"
    dest_train_lbls = PROJECT_ROOT / "data" / "rdd2022_yolo" / "labels" / "train"
    dest_val_imgs = PROJECT_ROOT / "data" / "rdd2022_yolo" / "images" / "val"
    dest_val_lbls = PROJECT_ROOT / "data" / "rdd2022_yolo" / "labels" / "val"

    for d in [dest_train_imgs, dest_train_lbls, dest_val_imgs, dest_val_lbls]:
        d.mkdir(parents=True, exist_ok=True)

    print(f"Querying repository {repo_id}...")
    files = api.list_repo_files(repo_id, repo_type="dataset")

    # Get train images and labels in shard_000
    train_files = [f for f in files if "data/images/train/shard_000/" in f and f.endswith(".jpg")]
    val_files = [f for f in files if "data/images/valid/shard_000/" in f and f.endswith(".jpg")]

    print(f"Available shard_000 images: {len(train_files)} train, {len(val_files)} valid")

    def fetch_and_save(img_repo_paths, target_img_dir, target_lbl_dir, count, split_name):
        downloaded = 0
        for img_rel in img_repo_paths[:count * 2]:
            if downloaded >= count:
                break
            stem = Path(img_rel).stem
            lbl_rel = f"data/labels/{split_name}/shard_000/{stem}.txt"
            if lbl_rel not in files:
                continue

            try:
                # Download image
                local_img = hf_hub_download(repo_id=repo_id, filename=img_rel, repo_type="dataset")
                # Download label
                local_lbl = hf_hub_download(repo_id=repo_id, filename=lbl_rel, repo_type="dataset")

                # Copy to project structure
                target_img = target_img_dir / f"{stem}.jpg"
                target_lbl = target_lbl_dir / f"{stem}.txt"

                with open(local_img, "rb") as f_in, open(target_img, "wb") as f_out:
                    f_out.write(f_in.read())
                with open(local_lbl, "rb") as f_in, open(target_lbl, "wb") as f_out:
                    f_out.write(f_in.read())

                downloaded += 1
                if downloaded % 10 == 0 or downloaded == count:
                    print(f"  [{split_name}] Downloaded {downloaded}/{count} road damage pairs")
            except Exception as e:
                print(f"  Warning downloading {stem}: {e}")

        return downloaded

    print(f"\nDownloading {num_train} training road damage pairs...")
    n_tr = fetch_and_save(train_files, dest_train_imgs, dest_train_lbls, num_train, "train")

    print(f"\nDownloading {num_val} validation road damage pairs...")
    n_vl = fetch_and_save(val_files, dest_val_imgs, dest_val_lbls, num_val, "valid")

    # Create dataset yaml
    yaml_path = PROJECT_ROOT / "data" / "rdd2022_yolo" / "rdd2022.yaml"
    data_dir_posix = (PROJECT_ROOT / "data" / "rdd2022_yolo").resolve().as_posix()
    yaml_content = f"""path: {data_dir_posix}
train: images/train
val: images/val

nc: 4
names:
  0: D00 - Longitudinal Crack
  1: D10 - Transverse Crack
  2: D20 - Alligator Crack
  3: D40 - Pothole
"""
    with open(yaml_path, "w") as f:
        f.write(yaml_content)

    print(f"\nDataset download complete:")
    print(f"  - Train pairs: {n_tr}")
    print(f"  - Val pairs:   {n_vl}")
    print(f"  - Config YAML: {yaml_path}")
    return yaml_path


if __name__ == "__main__":
    download_rdd_subset(num_train=40, num_val=10)
