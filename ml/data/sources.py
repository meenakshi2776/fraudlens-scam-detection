"""Dataset locations. Every source is pinned to a commit so training is repeatable."""

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"


@dataclass(frozen=True)
class Source:
    filename: str
    repo: str
    commit: str
    path: str

    @property
    def url(self) -> str:
        return f"https://raw.githubusercontent.com/{self.repo}/{self.commit}/{self.path}"


EMAILS = "rokibulroni/Phishing-Email-Dataset"
EMAILS_COMMIT = "7377a1d6a5e34661a7367ead397567670a893ea1"
PHISHING_DB = "Phishing-Database/Phishing.Database"
PHISHING_DB_COMMIT = "164a3ac7735b5fa568b85b61cceefedfe131a2f3"
DAK = "sausin/dak"
DAK_COMMIT = "eb85405083f2cbb7f4e19f0b0b801d0d25936242"
DAK_CLASSIFY = "android/classify/src/test/kotlin/app/dak/classify"
DAK_FINANCE = "android/finance/src/test/kotlin/app/dak/finance/parser/corpus"
PDD_COMMIT = "90b394d8f9fb5d5dc48400e8bf46b001ce42999f"

SOURCES = [
    Source(
        "uci_sms_spam.tsv",
        "justmarkham/pycon-2016-tutorial",
        "5339710562cc46c4a32a369d63f1e8751a18a54e",
        "data/sms.tsv",
    ),
    Source(
        "imc25_smishing.csv",
        "reportsmishing/Smishing-Dataset-IMC25",
        "a6175560b57387199871e51fbef6bc523d2516b4",
        "dataset/final_dataset_output.csv",
    ),
    Source(
        "exais_sms.zip",
        "AbayomiAlli/SMS-Spam-Dataset",
        "228408132fe5ab4edd884e8111c693bc1eabe385",
        "ExAIS_SMS%20Spam%20Dataset.zip",
    ),
    Source(
        "philippines_sms.csv",
        "scottleechua/data",
        "ad50c348c53f738645f78ee8baa8be5082a1de91",
        "spam-and-marketing-sms/text-messages.csv",
    ),
    Source(
        "india_telecom_sms.csv",
        "junioralive/india-spam-sms-classification",
        "09137cc677a7d8d24caef0817de41f55a6b3ed44",
        "dataset/spam_ham_india.csv",
    ),
    Source("dak_labelled.kt", DAK, DAK_COMMIT, f"{DAK_CLASSIFY}/corpus/LabelledCorpus.kt"),
    Source("dak_seed.kt", DAK, DAK_COMMIT, f"{DAK_CLASSIFY}/gen/SeedCorpus.kt"),
    Source("dak_finance_1.kt", DAK, DAK_COMMIT, f"{DAK_FINANCE}/SmsCorpus.kt"),
    Source("dak_finance_2.kt", DAK, DAK_COMMIT, f"{DAK_FINANCE}/SmsCorpusMore.kt"),
    Source("dak_finance_3.kt", DAK, DAK_COMMIT, f"{DAK_FINANCE}/InvestmentCorpus.kt"),
    Source("email_spamassassin.csv", EMAILS, EMAILS_COMMIT, "SpamAssasin.csv"),
    Source("email_ceas08.csv", EMAILS, EMAILS_COMMIT, "CEAS_08.csv"),
    Source("email_enron.csv", EMAILS, EMAILS_COMMIT, "Enron.csv"),
    Source("email_nazario.csv", EMAILS, EMAILS_COMMIT, "Nazario.csv"),
    Source("email_nigerian_fraud.csv", EMAILS, EMAILS_COMMIT, "Nigerian_Fraud.csv"),
    Source("pdd_phishing.json", "ebubekirbbr/pdd", PDD_COMMIT, "input/data_phishing_37175.json"),
    Source(
        "pdd_legitimate.json", "ebubekirbbr/pdd", PDD_COMMIT, "input/data_legitimate_36400.json"
    ),
    Source(
        "phishing_db_links.txt",
        PHISHING_DB,
        PHISHING_DB_COMMIT,
        "phishing-links-ACTIVE/phishing-links-ACTIVE1.txt",
    ),
    Source(
        "phishing_db_domains_1.txt",
        PHISHING_DB,
        PHISHING_DB_COMMIT,
        "phishing-domains-ACTIVE/phishing-domains-ACTIVE1.txt",
    ),
    Source(
        "phishing_db_domains_2.txt",
        PHISHING_DB,
        PHISHING_DB_COMMIT,
        "phishing-domains-ACTIVE/phishing-domains-ACTIVE2.txt",
    ),
    Source(
        "crux_top_origins.csv.gz",
        "zakird/crux-top-lists",
        "a0a59c5ec8d35e19975f04c456719b14769698d7",
        "data/global/202611.csv.gz",
    ),
]
