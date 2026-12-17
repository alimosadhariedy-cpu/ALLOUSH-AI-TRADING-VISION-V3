# ALLOUSH AI V3
Replace app.py and requirements.txt in the GitHub repository connected to Streamlit Cloud, then commit both files. Streamlit Cloud rebuilds automatically.

Run locally: `pip install -r requirements.txt` then `streamlit run app.py`.

Limitations: image-based heuristics only; no Olymp Trade live feed, no exact OHLC extraction, no reliable 45-second forecast. Pixel coordinates are not market prices; score is not a calibrated probability.
