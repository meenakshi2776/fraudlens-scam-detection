"""Build data/processed/messages.csv from the raw message corpora.

Usage: python -m ml.data.build_text

Label 1 means scam or phishing, 0 means legitimate. Marketing from known
businesses is unwanted, not fraudulent, so carrier promotions in ExAIS and the
"ads" and "gov" messages in the Philippines corpus are hard legitimate examples.
"""

import csv
import io
import re
import zipfile

import pandas as pd

from ml.data.grouping import group_split, near_duplicate_groups
from ml.data.sources import PROCESSED_DIR, RAW_DIR
from ml.text.preprocess import MAX_CHARS, normalise

ENRON_SAMPLE = 5000
MAX_PER_CAMPAIGN = 10
SEED = 42


def load_uci() -> pd.DataFrame:
    frame = pd.read_csv(
        RAW_DIR / "uci_sms_spam.tsv", sep="\t", names=["kind", "text"], quoting=csv.QUOTE_NONE
    )
    return frame.assign(label=(frame.kind == "spam").astype(int), source="uci_sms")


def load_imc25() -> pd.DataFrame:
    frame = pd.read_csv(RAW_DIR / "imc25_smishing.csv", low_memory=False)
    # "Wrong number" openers read as ordinary chat; the scam only appears in later replies.
    frame = frame[(frame.language == "English") & (frame.scam_type != "wrong number")]
    return frame.assign(label=1, source="imc25_smishing")


def load_exais() -> pd.DataFrame:
    rows = []
    with zipfile.ZipFile(RAW_DIR / "exais_sms.zip") as archive:
        for name in archive.namelist():
            if not name.endswith(".csv"):
                continue
            content = archive.read(name).decode("cp1252", errors="replace")
            for row in csv.reader(io.StringIO(content)):
                if len(row) > 7 and row[1].strip() == "receive":
                    rows.append(",".join(cell for cell in row[7:] if cell.strip()))
    return pd.DataFrame({"text": rows, "label": 0, "source": "exais_sms"})


def load_philippines() -> pd.DataFrame:
    with (RAW_DIR / "philippines_sms.csv").open(encoding="utf-8", newline="") as handle:
        rows = [(r[3], ",".join(r[4:])) for r in list(csv.reader(handle))[1:]]
    frame = pd.DataFrame(rows, columns=["kind", "text"])
    frame = frame[frame.kind.isin(["ads", "gov", "spam"]) & (frame.text != "<REDACTED>")]
    return frame.assign(label=(frame.kind == "spam").astype(int), source="philippines_sms")


def load_india() -> pd.DataFrame:
    frame = pd.read_csv(RAW_DIR / "india_telecom_sms.csv", encoding_errors="replace")
    # Its "spam" class mixes shop offers and OTPs with real fraud, so only "ham" is usable.
    frame = frame[frame.Label == "ham"].rename(columns={"Msg": "text"})
    return frame.assign(label=0, source="india_sms")


KOTLIN_STRING = r'"((?:[^"\\\n]|\\.)*)"'


def load_dak() -> pd.DataFrame:
    """Indian SMS written by the Dak project to test its message classifier. These are
    realistic but composed messages, not collected ones. See docs/data_sources.md.

    Its SPAM rows are skipped: several are only suspicious because of the sender's
    number, which FraudLens never sees."""
    texts = []
    for name in ("dak_labelled.kt", "dak_seed.kt"):
        source = (RAW_DIR / name).read_text(encoding="utf-8")
        labelled = re.findall(rf"c\((\w+), {KOTLIN_STRING}, {KOTLIN_STRING}\)", source)
        labelled += [
            (kind, "", text)
            for kind, text in re.findall(rf"Category\.(\w+) to {KOTLIN_STRING}", source)
        ]
        texts += [text for kind, _, text in labelled if kind != "SPAM"]
    for name in ("dak_finance_1.kt", "dak_finance_2.kt", "dak_finance_3.kt"):
        source = (RAW_DIR / name).read_text(encoding="utf-8")
        for sender, body in re.findall(rf"{KOTLIN_STRING},\s*{KOTLIN_STRING},\s*(?!null)", source):
            if len(body.split()) >= 5 and " " not in sender:
                texts.append(body)
    texts = [text.replace("\\n", "\n") for text in texts]
    return pd.DataFrame({"text": texts, "label": 0, "source": "dak_sms"})


def load_email(name: str, label: int, limit: int | None = None) -> pd.DataFrame:
    frame = pd.read_csv(RAW_DIR / f"email_{name}.csv", low_memory=False, encoding_errors="replace")
    frame = frame[(frame.label == label) & frame.body.notna()]
    if limit and len(frame) > limit:
        frame = frame.sample(limit, random_state=SEED)
    text = frame.subject.fillna("") + "\n" + frame.body
    return pd.DataFrame({"text": text.str[:MAX_CHARS], "label": label, "source": f"email_{name}"})


def main() -> None:
    frames = [
        load_uci(),
        load_imc25(),
        load_exais(),
        load_philippines(),
        load_india(),
        load_dak(),
        load_email("spamassassin", 0),
        load_email("ceas08", 0),
        load_email("enron", 0, ENRON_SAMPLE),
        load_email("nazario", 1),
        load_email("nigerian_fraud", 1),
    ]
    data = pd.concat([f[["text", "label", "source"]] for f in frames], ignore_index=True)
    print("raw rows by source and label\n", data.groupby(["source", "label"]).size(), sep="")

    data = data.dropna(subset=["text"])
    data["clean"] = data.text.map(normalise)
    data = data[data.clean.str.split().str.len() >= 3]
    print(f"\nusable after cleaning: {len(data)}")

    conflicts = data.groupby("clean").label.transform("nunique") > 1
    data = data[~conflicts].drop_duplicates("clean").reset_index(drop=True)
    print(f"after exact duplicates and {conflicts.sum()} label conflicts removed: {len(data)}")

    data["group"] = near_duplicate_groups(data.clean.tolist())
    sizes = data.group.value_counts()
    print(f"near-duplicate groups: {len(sizes)}, largest {sizes.iloc[0]}")
    data = data.sample(frac=1, random_state=SEED).groupby("group").head(MAX_PER_CAMPAIGN)
    data = data.sort_index().reset_index(drop=True)

    data["split"] = group_split(data.group.to_numpy(), data.label.to_numpy(), SEED)
    print("\nfinal rows\n", data.groupby(["source", "label", "split"]).size().unstack(), sep="")
    print(data.groupby(["split", "label"]).size().unstack())

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    data.to_csv(PROCESSED_DIR / "messages.csv", index=False)


if __name__ == "__main__":
    main()
