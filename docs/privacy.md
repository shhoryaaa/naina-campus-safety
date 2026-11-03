# Privacy by design
- Person detection only. No face recognition, biometrics, names, or appearance-based ReID.
- Tracking IDs are temporary, per camera session; the tracker is reset when a session ends. IDs are never written to the database and never appear in event text.
- No cross-camera matching, no persistent movement histories (only anonymous counts and zone events are stored).
- Raw video is not retained (setting is locked off); uploaded files in `data/uploads/` are git-ignored—delete after use.
- Retention: configurable in Settings; "Purge" deletes older events and snapshots.
- Alerts describe observable events (e.g. "zone occupied outside operating hours"), never people's intent.
- Deployments on real campuses need institutional approval, signage and local-law review.
