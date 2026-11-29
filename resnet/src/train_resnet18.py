"""Train the first MarineSee V4 ResNet-18 baseline on Colab."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import random
import shutil

from PIL import Image, ImageEnhance, ImageOps
from sklearn.metrics import classification_report, confusion_matrix
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
import torchvision
from torchvision.models import ResNet18_Weights, resnet18
from torchvision.transforms import Compose, Resize, ToTensor, Normalize

LABELS = [
    "Cymodocea rotundata", "Cymodocea serrulata", "Enhalus acoroides",
    "Halodule pinifolia", "Halodule uninervis", "Halophila minor",
    "Halophila ovalis", "Syringodium isoetifolium", "Thalassia hemprichii",
]
COUNTS = {"train": 8696, "validation": 382, "test": 471}
SEED = 42
SIZE = 160
BATCH = 64
EPOCHS = 8
LR = 0.0003
WEIGHTS = ResNet18_Weights.IMAGENET1K_V1
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
TRANSFORM = Compose([Resize((SIZE, SIZE)), ToTensor(), Normalize(MEAN, STD)])


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def load_split(manifest):
    rows = json.loads(manifest)["photos"]
    if Counter(row["split"] for row in rows) != COUNTS:
        raise ValueError("Unexpected V4 split counts")
    if {row["species"] for row in rows} != set(LABELS):
        raise ValueError("Unexpected V4 species labels")
    seen_paths = set()
    assignments = {}
    for row in rows:
        path = Path(row["path"])
        if path.is_absolute() or ".." in path.parts or path.parts[:1] != ("species",):
            raise ValueError(f"Unexpected dataset path: {path}")
        if path in seen_paths:
            raise ValueError(f"Duplicate manifest path: {path}")
        seen_paths.add(path)
        for field in ("sha256", "group"):
            key = (field, row[field])
            if row[field] and assignments.setdefault(key, row["split"]) != row["split"]:
                raise ValueError(f"{field} crosses splits: {row[field]}")
    return rows


def stage_photos(rows, source, cache):
    for index, row in enumerate(rows, 1):
        relative = row["path"]
        target = cache / relative
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == row["sha256"]:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".part")
        shutil.copyfile(source / relative, temporary)
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != row["sha256"]:
            raise ValueError(f"Drive photo differs from the manifest: {relative}")
        temporary.replace(target)
        if index % 1000 == 0:
            print(f"Staged {index:,}/{len(rows):,} photos", flush=True)


class Photos(Dataset):
    def __init__(self, rows, root, size=SIZE):
        self.rows = rows
        self.root = root
        self.transform = TRANSFORM if size == SIZE else Compose(
            [Resize((size, size)), ToTensor(), Normalize(MEAN, STD)],
        )

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        root = Path(__file__).resolve().parents[2] if row.get("root") == "repo" else self.root
        path = root / row["path"]
        try:
            with Image.open(path) as photo:
                rgb = ImageOps.exif_transpose(photo).convert("RGB")
                if transform := row.get("transform"):
                    if transform["flip"]:
                        rgb = ImageOps.mirror(rgb)
                    rgb = ImageEnhance.Brightness(rgb).enhance(transform["brightness"])
                pixels = self.transform(rgb)
        except OSError as error:
            raise RuntimeError(f"Could not decode {path}") from error
        return pixels, LABELS.index(row["species"])


def run_epoch(model, loader, criterion, scaler, optimizer=None):
    training = optimizer is not None
    model.train(training)
    loss_sum = torch.zeros((), device="cuda")
    targets, predictions = [], []
    with torch.set_grad_enabled(training):
        for images, labels in loader:
            images = images.to("cuda", non_blocking=True)
            labels = labels.to("cuda", non_blocking=True)
            if training:
                optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device_type="cuda", dtype=torch.float16):
                logits = model(images)
                loss = criterion(logits, labels)
            if training:
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            loss_sum += loss.detach() * labels.size(0)
            targets.append(labels)
            predictions.append(logits.detach().argmax(1))
    actual = torch.cat(targets).cpu().numpy()
    predicted = torch.cat(predictions).cpu().numpy()
    return loss_sum.item() / len(actual), actual, predicted


def metrics(actual, predicted):
    return classification_report(
        actual, predicted, labels=list(range(len(LABELS))), target_names=LABELS,
        output_dict=True, zero_division=0,
    )


def smoke_test(source):
    if not torch.cuda.is_available():
        raise SystemExit("CUDA-enabled PyTorch could not access the GPU.")
    torch.manual_seed(SEED)
    rows = load_split((source / "split.json").read_bytes())
    train_rows = [row for row in rows if row["split"] == "train"][:2 * BATCH]
    loader = DataLoader(Photos(train_rows, source), batch_size=BATCH, num_workers=2,
                        pin_memory=True)
    model = resnet18(weights=WEIGHTS)
    model.fc = nn.Linear(model.fc.in_features, len(LABELS))
    model.cuda()
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    loss, _, _ = run_epoch(model, loader, nn.CrossEntropyLoss(),
                           torch.amp.GradScaler("cuda"), optimizer)
    print(f"Smoke test passed on {torch.cuda.get_device_name()}: "
          f"{len(train_rows)} photos, batch size {BATCH}, loss {loss:.4f}, "
          f"peak CUDA allocation {torch.cuda.max_memory_allocated() / 2**20:.0f} MiB",
          flush=True)


def main(source, cache, output, originals_only=False, balanced_selection=None, incoming_split=None,
         size=SIZE, skip_test=False):
    if not torch.cuda.is_available():
        raise SystemExit("Enable a GPU in Colab via Runtime > Change runtime type.")
    random.seed(SEED)
    torch.manual_seed(SEED)
    torch.backends.cudnn.benchmark = os.name != "nt"
    num_workers = 0 if os.name == "nt" else 2

    manifest = (source / "split.json").read_bytes()
    rows = load_split(manifest)
    fit_rows = [row for row in rows if row["split"] == "validation" or
                (row["split"] == "train" and (not originals_only or row["batch"] == "existing"))]
    validation_only = originals_only or balanced_selection is not None or incoming_split is not None
    selection_hash = None
    incoming_hash = None
    incoming_test_rows = []
    if incoming_split is not None:
        incoming_bytes = incoming_split.read_bytes()
        incoming_hash = hashlib.sha256(incoming_bytes).hexdigest()
        incoming = json.loads(incoming_bytes)
        if incoming["source_split_sha256"] != hashlib.sha256(manifest).hexdigest():
            raise ValueError("Incoming split was built from a different base split")
        eligible = {row["path"]: row for row in rows
                    if row["split"] == "train" and row["batch"] == "incoming"}
        fit_rows = []
        for row in incoming["photos"]:
            original = eligible.pop(row["path"], None)
            if original is None or row != dict(original, split=row["split"]):
                raise ValueError(f"Invalid incoming split photo: {row['path']}")
            fit_rows.append(row)
        counts = Counter(row["split"] for row in fit_rows)
        if eligible or counts not in ({"train": 5662, "validation": 999},
                                      {"train": 4663, "validation": 999, "test": 999}):
            raise ValueError("Unexpected incoming split counts")
        incoming_test_rows = [row for row in fit_rows if row["split"] == "test"]
        fit_rows = [row for row in fit_rows if row["split"] != "test"]
    if balanced_selection is not None:
        selection_bytes = balanced_selection.read_bytes()
        selection_hash = hashlib.sha256(selection_bytes).hexdigest()
        selection = json.loads(selection_bytes)
        if selection["split_sha256"] != hashlib.sha256(manifest).hexdigest():
            raise ValueError("Balanced selection was built from a different split")
        if Counter(row["species"] for row in selection["training"]) != dict.fromkeys(LABELS, 1000):
            raise ValueError("Expected 1,000 balanced training examples per class")
        training_paths = {row["path"]: row["species"] for row in rows if row["split"] == "train"}
        for row in selection["training"]:
            parent = row["parent"] if row["root"] == "repo" else row["path"]
            if training_paths.get(parent) != row["species"]:
                raise ValueError(f"Invalid balanced training source: {parent}")
        fit_rows = [dict(row, split="train") for row in selection["training"]]
        fit_rows.extend(row for row in rows if row["split"] == "validation")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "run.json", {
        "model": "resnet18", "weights": str(WEIGHTS), "labels": LABELS,
        "preprocessing": {"exif_transpose": True, "color": "RGB",
                          "resize": [size, size], "interpolation": "bilinear",
                          "antialias": True, "pixel_scale": "1/255",
                          "mean": MEAN, "std": STD,
                          "augmentation": ["fixed flip/brightness variants"] if selection_hash else []},
        "seed": SEED, "optimizer": "AdamW", "weight_decay": 0.01,
        "learning_rate": LR, "batch_size": BATCH, "epochs": EPOCHS,
        "precision": "CUDA AMP float16", "device": torch.cuda.get_device_name(),
        "torch": torch.__version__, "torchvision": torchvision.__version__,
        "split_sha256": hashlib.sha256(manifest).hexdigest(), "split_counts": COUNTS,
        "originals_only": originals_only,
        "evaluate_test": not validation_only or bool(incoming_test_rows and not skip_test),
        "balanced_selection_sha256": selection_hash,
        "incoming_split_sha256": incoming_hash,
        "incoming_test_count": len(incoming_test_rows),
        "loader_workers": num_workers, "cudnn_benchmark": torch.backends.cudnn.benchmark,
        "fit_counts": dict(Counter(row["split"] for row in fit_rows)),
    })

    stage_photos(list({row["path"]: row for row in fit_rows if row.get("root") != "repo"}.values()),
                 source, cache)
    loaders = {}
    for split in ("train", "validation"):
        dataset = Photos([row for row in fit_rows if row["split"] == split], cache, size)
        loaders[split] = DataLoader(
            dataset, batch_size=BATCH, shuffle=split == "train", num_workers=num_workers,
            pin_memory=True, persistent_workers=num_workers > 0,
        )

    model = resnet18(weights=WEIGHTS)
    model.fc = nn.Linear(model.fc.in_features, len(LABELS))
    model.cuda()
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
    scaler = torch.amp.GradScaler("cuda")
    best_f1 = -1.0
    history = []
    checkpoint = output / "best.pt"
    for epoch in range(1, EPOCHS + 1):
        train_loss, train_y, train_pred = run_epoch(
            model, loaders["train"], criterion, scaler, optimizer,
        )
        val_loss, val_y, val_pred = run_epoch(model, loaders["validation"], criterion, scaler)
        val_report = metrics(val_y, val_pred)
        val_f1 = val_report["macro avg"]["f1-score"]
        record = {
            "epoch": epoch, "train_loss": train_loss, "validation_loss": val_loss,
            "train_accuracy": float((train_y == train_pred).mean()),
            "validation_accuracy": float((val_y == val_pred).mean()),
            "validation_macro_f1": val_f1,
        }
        history.append(record)
        print(json.dumps(record), flush=True)
        write_json(output / "history.json", history)
        if val_f1 > best_f1:
            temporary = checkpoint.with_suffix(".tmp")
            torch.save(model.state_dict(), temporary)
            temporary.replace(checkpoint)
            best_f1 = val_f1
            write_json(output / "selection.json", record)

    write_json(output / "label_map.json", dict(enumerate(LABELS)))
    if incoming_split is not None:
        model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
        if incoming_test_rows:
            if skip_test:
                print(f"Saved incoming validation results to {output}", flush=True)
                return
            stage_photos(incoming_test_rows, source, cache)
            loader = DataLoader(Photos(incoming_test_rows, cache, size), batch_size=BATCH,
                                num_workers=num_workers, pin_memory=True)
            loss, actual, predicted = run_epoch(model, loader, criterion, scaler)
            report = metrics(actual, predicted)
            write_json(output / "test-incoming.json", {
                "checkpoint": json.loads((output / "selection.json").read_bytes()),
                "photos": len(actual), "correct": int((actual == predicted).sum()),
                "loss": loss, "accuracy": report["accuracy"],
                "macro_f1": report["macro avg"]["f1-score"],
                "classification_report": report, "confusion_matrix_labels": LABELS,
                "confusion_matrix": confusion_matrix(
                    actual, predicted, labels=list(range(len(LABELS))),
                ).tolist(),
            })
            print(f"Saved incoming validation and test results to {output}", flush=True)
            return
        independent_rows = [row for row in rows if row["split"] == "validation"]
        stage_photos(independent_rows, source, cache)
        comparison_loaders = {
            "incoming": loaders["validation"],
            "inaturalist": DataLoader(Photos(independent_rows, cache, size), batch_size=BATCH,
                                      num_workers=num_workers, pin_memory=True),
        }
        for name, loader in comparison_loaders.items():
            loss, actual, predicted = run_epoch(model, loader, criterion, scaler)
            report = metrics(actual, predicted)
            write_json(output / f"validation-{name}.json", {
                "loss": loss, "accuracy": report["accuracy"],
                "macro_f1": report["macro avg"]["f1-score"], "classification_report": report,
                "confusion_matrix_labels": LABELS,
                "confusion_matrix": confusion_matrix(
                    actual, predicted, labels=list(range(len(LABELS))),
                ).tolist(),
            })
    if validation_only:
        print(f"Saved validation-only results to {output}", flush=True)
        return
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    test_rows = [row for row in rows if row["split"] == "test"]
    stage_photos(test_rows, source, cache)
    test_loader = DataLoader(Photos(test_rows, cache, size), batch_size=BATCH, num_workers=num_workers,
                             pin_memory=True)
    loss, actual, predicted = run_epoch(model, test_loader, criterion, scaler)
    report = metrics(actual, predicted)
    write_json(output / "test.json", {
        "loss": loss, "accuracy": report["accuracy"],
        "macro_f1": report["macro avg"]["f1-score"],
        "meets_study_target": report["accuracy"] >= 0.85,
        "classification_report": report,
        "confusion_matrix_labels": LABELS,
        "confusion_matrix": confusion_matrix(
            actual, predicted, labels=list(range(len(LABELS))),
        ).tolist(),
    })
    print(f"Saved results to {output}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("cache", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--smoke-test", action="store_true",
                        help="Check two training batches on CUDA without saving a run.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--originals-only", action="store_true",
                      help="Fit on the existing photo batch and evaluate only on validation.")
    mode.add_argument("--balanced-selection", type=Path,
                      help="Fit on the fixed balanced manifest and evaluate only on validation.")
    mode.add_argument("--incoming-split", type=Path,
                      help="Fit on the incoming split and report both validation sources.")
    parser.add_argument("--image-size", type=int, choices=(160, 320), default=SIZE)
    parser.add_argument("--skip-test", action="store_true",
                        help="Skip test scoring for a three-way incoming split.")
    args = parser.parse_args()
    if args.smoke_test:
        smoke_test(args.source)
    elif args.cache is None or args.output is None:
        parser.error("cache and output are required for full training")
    else:
        if args.skip_test and args.incoming_split is None:
            parser.error("--skip-test requires --incoming-split")
        main(args.source, args.cache, args.output, args.originals_only, args.balanced_selection,
             args.incoming_split, args.image_size, args.skip_test)
