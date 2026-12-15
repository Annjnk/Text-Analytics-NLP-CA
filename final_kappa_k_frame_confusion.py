import pandas as pd
from sklearn.metrics import cohen_kappa_score

LABELS = ["innovation_opportunity", "risk_safety", "regulation_governance", "rights_privacy",
          "economy_labour", "misinformation_integrity", "none"]


path="C:/Users/yukik/Downloads"
a = pd.read_csv(f"{path}/test_uuga_labelled.csv", keep_default_na=False, encoding="utf-8-sig")
b = pd.read_csv(f"{path}/test_anujin_filled.csv", keep_default_na=False, encoding="utf-8-sig")
a = a[a["label_id"] != 0]          
b = b[b["label_id"] != 0]

m = a[["label_id", "human_frame"]].merge(b[["label_id", "human_frame"]], on="label_id", suffixes=("_A", "_B"))

same = (m["human_frame_A"] == m["human_frame_B"])
print("excerpts:", len(m))
print("same label:", same.sum(), f"({same.mean():.1%})")
print("kappa:", round(cohen_kappa_score(m["human_frame_A"], m["human_frame_B"], labels=LABELS), 3))


pd.DataFrame({"metric": ["excerpts", "same_label", "percent_agreement", "cohen_kappa"],
              "value": [len(m), int(same.sum()), round(same.mean(), 3),
                        round(cohen_kappa_score(m["human_frame_A"], m["human_frame_B"], labels=LABELS), 3)]}
            ).to_csv("final_kappa_k_frame.csv", index=False)
m[~same].to_csv("final_kappa_k_frame_disagreements.csv", index=False)