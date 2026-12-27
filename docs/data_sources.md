# Data sources

Exact repositories, commits and file paths are in [`ml/data/sources.py`](../ml/data/sources.py). None of the raw data is redistributed here.

## Messages

| Source | Used as | Rows after cleaning | Licence |
| --- | --- | ---: | --- |
| [Smishing Dataset, IMC 2025](https://github.com/reportsmishing/Smishing-Dataset-IMC25) (Agarwal, Papasavva, Suarez-Tangil, Vasek) | scam | 11,326 | CC BY 4.0 |
| [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/) (Almeida, Hidalgo) | both | 5,046 | CC BY 4.0 |
| [Spam and marketing SMS](https://github.com/scottleechua/data) (Scottlee Chua) | both | 1,522 | CC BY 4.0 |
| [India Spam SMS](https://github.com/junioralive/india-spam-sms-classification) (junioralive), "ham" only | legitimate | 1,068 | MIT |
| [Dak message corpora](https://github.com/sausin/dak) (Saurabh) | legitimate | 553 | MIT |
| [ExAIS SMS](https://github.com/AbayomiAlli/SMS-Spam-Dataset) (Onashoga, Abayomi-Alli, Sodiya, Ojo) | legitimate | 2,699 | none stated |
| [Phishing email collection](https://github.com/rokibulroni/Phishing-Email-Dataset): SpamAssassin, CEAS 2008 and Enron ham | legitimate | 24,996 | none stated |
| Same collection: Nazario and Nigerian Fraud | scam | 4,292 | none stated |

Three choices need explaining.

- **Marketing is not fraud.** ExAIS labels carrier promotions as spam, and the Philippines corpus has an "ads" class. Both are used as legitimate examples, because the model should not call a shop offer a scam.
- **The Dak messages are composed, not collected.** They were written by that project's author to mirror real Indian bank, OTP and delivery formats, with invented names and numbers. No open corpus of real transactional messages was found, and without this source the model rated nearly every bank alert as a scam. Only its non-spam rows are used.
- **Excluded rows.** Non-English messages and "wrong number" openers from the IMC data, and the "spam" class of the India data, which mixes real fraud with shop offers and OTPs.

## URLs

| Source | Used as | Rows | Licence |
| --- | --- | ---: | --- |
| [PDD](https://github.com/ebubekirbbr/pdd) (Sahingoz, Buber, Demir, Diri, 2019) | both | 38,699 | none stated |
| [Phishing.Database](https://github.com/Phishing-Database/Phishing.Database), active links, 26 December 2026 | phishing | 20,000 | MIT |
| [CrUX top lists](https://github.com/zakird/crux-top-lists), November 2026 (Chrome UX Report data) | legitimate | 20,000 | none stated in the repository |

Two derived files ship with the app: hashes of the Phishing.Database active hosts, and hashes of the 100,000 most visited hosts in CrUX.

## Sources without a stated licence

ExAIS, PDD and the email collection are published for research but their repositories carry no licence file. They are used only to fit model parameters. Check with their authors before you reuse the raw data or use this project commercially.

## External check

Bank alert formats from the tests of [PennyWise](https://github.com/sarim2000/pennywiseai-tracker) (AGPL-3.0) are used to measure false alarms. They are never used for training and are not copied into this repository.
