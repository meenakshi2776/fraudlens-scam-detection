# Testing

```bash
pip install -r requirements-dev.txt
python -m pytest
ruff check .
```

The tests use the committed models and need no datasets or network.

| File | Covers |
| --- | --- |
| `test_text_preprocessing.py` | Tokens, anonymisation tags, Unicode tricks, truncation |
| `test_text_model.py` | Predictions, word explanations, unfamiliar languages |
| `test_urls.py` | Validation, domain extraction, features, brand imitation |
| `test_risk.py` | Score formula, category edges, configuration errors |
| `test_indicators.py` | Each main rule, safety advice that must not trigger, advice text |
| `test_analysis.py` | Whole analyses, demonstration examples, no network access |
| `test_history.py` | Storage, isolation, search, deletion, expiry, masking |
| `test_api.py` | Pages, endpoints, errors, cookies, headers, consent, log privacy |
| `test_streamlit_app.py` | Streamlit pages, same result as the shared engine, consent, history |
| `test_list_refresh.py` | Phishing list updates, and keeping the old list when a download fails |
| `test_data.py` | Grouped splits, host lists, consistency of reported metrics |

The interface was also checked in Chrome at 1280 and 390 pixels wide for console errors and horizontal scrolling.
