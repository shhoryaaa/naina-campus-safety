import pandas as pd


def _ts(df):
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def hourly_events(ev):
    if ev.empty: return pd.DataFrame({"hour": range(24), "events": 0})
    h = _ts(ev)["timestamp"].dt.hour.value_counts().reindex(range(24), fill_value=0)
    return h.rename_axis("hour").reset_index(name="events")


def daily_events(ev):
    if ev.empty: return pd.DataFrame(columns=["date", "events"])
    d = _ts(ev)["timestamp"].dt.date.value_counts().sort_index()
    return d.rename_axis("date").reset_index(name="events")


def category_counts(ev):
    return ev["category"].value_counts().rename_axis("category").reset_index(name="events")


def occupancy_trend(snap, freq="15min"):
    s = _ts(snap[snap["zone"].isna()])
    if s.empty: return pd.DataFrame(columns=["timestamp", "people"])
    return s.set_index("timestamp")["count"].resample(freq).mean().dropna().rename("people").reset_index()


def zone_occupancy(snap):
    s = snap[snap["zone"].notna()]
    if s.empty: return pd.DataFrame(columns=["zone", "mean", "max"])
    return s.groupby("zone")["count"].agg(mean="mean", max="max").reset_index()


def peak_occupancy(snap, top=5):
    s = _ts(snap[snap["zone"].isna()])
    return s.nlargest(top, "count")[["timestamp", "camera", "count"]] if not s.empty else s


def events_csv(ev) -> bytes:
    return ev.to_csv(index=False).encode("utf-8")


def summary(ev, snap):
    return {"total_events": len(ev), "high_or_critical": int(ev["severity"].isin(["high", "critical"]).sum()) if len(ev) else 0,
            "unresolved": int((~ev["resolved"]).sum()) if len(ev) else 0,
            "peak_occupancy": int(snap[snap["zone"].isna()]["count"].max()) if len(snap) and snap["zone"].isna().any() else 0}
