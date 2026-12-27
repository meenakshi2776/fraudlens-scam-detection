# Data

No dataset is stored in this repository. The scripts download each one from a pinned commit of its public source.

```bash
python -m ml.data.download          # data/raw, about 180 MB
python -m ml.data.build_text        # data/processed/messages.csv
python -m ml.data.build_url         # data/processed/urls.csv.gz
python -m ml.data.build_reputation  # models/known_phishing.npy, models/popular_hosts.npy
```

`data/raw` contains real phishing messages and addresses. Do not open the links. Sources and licences are listed in [docs/data_sources.md](../docs/data_sources.md).
