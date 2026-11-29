from itertools import combinations

from PIL import Image
import imagehash


def perceptual_hashes(path):
    with Image.open(path) as image:
        return str(imagehash.phash(image.convert("RGB"), hash_size=16, highfreq_factor=4))


def hamming(first, second):
    return (int(first, 16) ^ int(second, 16)).bit_count()


def add_phashes(rows):
    output = []
    for row in rows:
        item = dict(row)
        item["phash"] = perceptual_hashes(item["absolute_path"])
        output.append(item)
    return output


def find_pairs(rows, dhash_limit=4, phash_limit=8):
    pairs = []
    for first, second in combinations(rows, 2):
        same_label = first["species"] == second["species"]
        same_split = first["split"] == second["split"]
        same_sha = first["sha256"] == second["sha256"]
        if same_label and same_split and not same_sha:
            continue
        d_distance = hamming(first["dhash"], second["dhash"])
        p_distance = hamming(first["phash"], second["phash"])
        if not (same_sha or d_distance <= dhash_limit or p_distance <= phash_limit):
            continue
        reasons = []
        if same_sha:
            reasons.append("identical_sha256")
        if d_distance <= dhash_limit:
            reasons.append("existing_dhash")
        if p_distance <= phash_limit:
            reasons.append("imagehash_phash")
        if not same_label:
            reasons.append("cross_label")
        if not same_split:
            reasons.append("train_validation" if {first["split"], second["split"]} == {"train", "validation"}
                           else "cross_split")
        pairs.append({
            "first_path": first["path"],
            "second_path": second["path"],
            "first_label": first["species"],
            "second_label": second["species"],
            "first_split": first["split"],
            "second_split": second["split"],
            "first_group": first["group"],
            "second_group": second["group"],
            "first_observation_id": first["observation_id"],
            "second_observation_id": second["observation_id"],
            "same_group": first["group"] == second["group"],
            "dhash_distance": d_distance,
            "phash_distance": p_distance,
            "same_sha256": same_sha,
            "reasons": ";".join(reasons),
        })
    pairs.sort(key=lambda row: (
        0 if "cross_label" in row["reasons"] else 1 if "train_validation" in row["reasons"] else 2,
        row["dhash_distance"], row["phash_distance"], row["first_path"], row["second_path"]))
    return pairs
