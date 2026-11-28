"""
Resumable Multithreaded Downloader for 800 RDD2022 Road Damage Image-Label Pairs.
Downloads until exactly 650 train pairs and 150 val pairs exist in data/rdd2022_yolo.
"""

import os
import sys
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from huggingface_hub import HfApi, hf_hub_download

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ID = "dronefreak/RDD2022"


def download_pair(item_info, target_img_dir, target_lbl_dir, repo_id):
    img_path, lbl_path, stem = item_info
    dest_img = target_img_dir / f"{stem}.jpg"
    dest_lbl = target_lbl_dir / f"{stem}.txt"

    if dest_img.exists() and dest_lbl.exists():
        return True, stem

    try:
        local_img = hf_hub_download(repo_id=repo_id, filename=img_path, repo_type="dataset")
        local_lbl = hf_hub_download(repo_id=repo_id, filename=lbl_path, repo_type="dataset")

        shutil.copy2(local_img, dest_img)
        shutil.copy2(local_lbl, dest_lbl)
        return True, stem
    except Exception as e:
        return False, f"{stem}: {e}"


def download_dataset(target_train: int = 650, target_val: int = 150, max_workers: int = 10):
    api = HfApi()

    dest_train_imgs = PROJECT_ROOT / "data" / "rdd2022_yolo" / "images" / "train"
    dest_train_lbls = PROJECT_ROOT / "data" / "rdd2022_yolo" / "labels" / "train"
    dest_val_imgs = PROJECT_ROOT / "data" / "rdd2022_yolo" / "images" / "val"
    dest_val_lbls = PROJECT_ROOT / "data" / "rdd2022_yolo" / "labels" / "val"

    for d in [dest_train_imgs, dest_train_lbls, dest_val_imgs, dest_val_lbls]:
        d.mkdir(parents=True, exist_ok=True)

    existing_train = {f.stem for f in dest_train_imgs.glob("*.jpg") if (dest_train_lbls / f"{f.stem}.txt").exists()}
    existing_val = {f.stem for f in dest_val_imgs.glob("*.jpg") if (dest_val_lbls / f"{f.stem}.txt").exists()}

    needed_train = max(0, target_train - len(existing_train))
    needed_val = max(0, target_val - len(existing_val))

    print(f"Current local dataset status:")
    print(f"  Train pairs: {len(existing_train)} (need {needed_train} more)")
    print(f"  Val pairs:   {len(existing_val)} (need {needed_val} more)")

    # Download needed val pairs first
    if needed_val > 0:
        print(f"\nFetching validation candidate list...")
        val_img_tree = api.list_repo_tree(REPO_ID, path_in_repo="data/images/valid/shard_000", repo_type="dataset")
        val_lbl_tree = api.list_repo_tree(REPO_ID, path_in_repo="data/labels/valid/shard_000", repo_type="dataset")

        val_lbl_stems = {Path(i.path).stem: i.path for i in val_lbl_tree if i.path.endswith(".txt")}
        val_pairs = []
        for i in val_img_tree:
            if i.path.endswith(".jpg"):
                stem = Path(i.path).stem
                if stem not in existing_val and stem in val_lbl_stems:
                    val_pairs.append((i.path, val_lbl_stems[stem], stem))
                    if len(val_pairs) >= needed_val:
                        break

        print(f"Downloading {len(val_pairs)} new validation pairs...")
        completed_val = 0
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(download_pair, p, dest_val_imgs, dest_val_lbls, REPO_ID): p for p in val_pairs}
            for future in as_completed(futures):
                ok, msg = future.result()
                if ok:
                    completed_val += 1
                    if completed_val % 25 == 0 or completed_val == len(val_pairs):
                        print(f"  [Val] {completed_val}/{len(val_pairs)} downloaded")

    # Download needed train pairs
    if needed_train > 0:
        print(f"\nFetching training candidate list...")
        train_img_tree = api.list_repo_tree(REPO_ID, path_in_repo="data/images/train/shard_000", repo_type="dataset")
        train_lbl_tree = api.list_repo_tree(REPO_ID, path_in_repo="data/labels/train/shard_000", repo_type="dataset")

        train_lbl_stems = {Path(i.path).stem: i.path for i in train_lbl_tree if i.path.endswith(".txt")}
        train_pairs = []
        for i in train_img_tree:
            if i.path.endswith(".jpg"):
                stem = Path(i.path).stem
                if stem not in existing_train and stem in train_lbl_stems:
                    train_pairs.append((i.path, train_lbl_stems[stem], stem))
                    if len(train_pairs) >= needed_train:
                        break

        print(f"Downloading {len(train_pairs)} new training pairs...")
        completed_train = 0
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(download_pair, p, dest_train_imgs, dest_train_lbls, REPO_ID): p for p in train_pairs}
            for future in as_completed(futures):
                ok, msg = future.result()
                if ok:
                    completed_train += 1
                    if completed_train % 50 == 0 or completed_train == len(train_pairs):
                        print(f"  [Train] {completed_train}/{len(train_pairs)} downloaded")

    # Update yaml config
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

    final_train = len([f for f in dest_train_imgs.glob("*.jpg") if (dest_train_lbls / f"{f.stem}.txt").exists()])
    final_val = len([f for f in dest_val_imgs.glob("*.jpg") if (dest_val_lbls / f"{f.stem}.txt").exists()])

    print(f"\n==========================================")
    print(f" Dataset Ready:")
    print(f"  - Train pairs: {final_train}")
    print(f"  - Val pairs:   {final_val}")
    print(f"  - Total images: {final_train + final_val}")
    print(f"  - Config YAML: {yaml_path}")
    print(f"==========================================")
    return final_train + final_val


if __name__ == "__main__":
    download_dataset(target_train=650, target_val=150, max_workers=10)
