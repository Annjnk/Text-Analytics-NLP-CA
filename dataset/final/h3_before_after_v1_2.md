# H3: CA1 findings rescored with lexicon v1.2

Produced by `final_15_rerun_ca1_h3.py --lexicon dataset/frames/frame_keywords.json`. CA1 method unchanged (rarefied entropy K = 5, 1,000 repeats; cluster bootstrap 5,000 draws, seed 42). Differences are chatbot minus news, 95% intervals.

The same corpus was used to choose the v2.0 fixes (dev documents are part of it), which we state as a limitation.

| result | CA1 (v1.2) | this run (v1.2) | verdict |
|---|---|---|---|
| balance score, Llama vs news | -0.004 [-0.035, +0.027] | -0.004 [-0.035, +0.027] | stays undetected |
| balance score, Qwen vs news | +0.058 [+0.037, +0.078] | +0.058 [+0.037, +0.078] | holds |
| balance score, chatbots pooled vs news | +0.027 [+0.002, +0.051] | +0.027 [+0.002, +0.051] | holds |
| regulation_governance share gap, Llama | +0.034 [-0.031, +0.100] | +0.033 [-0.031, +0.100] | stays undetected; does not shrink |
| economy_labour share gap, Llama | -0.114 [-0.188, -0.022] | -0.114 [-0.188, -0.022] | holds |
| regulation_governance share gap, Qwen | +0.087 [+0.040, +0.131] | +0.087 [+0.040, +0.131] | holds; does not shrink |
| economy_labour share gap, Qwen | -0.114 [-0.172, -0.041] | -0.114 [-0.172, -0.041] | holds |
| regulation_governance share gap, chatbots pooled | +0.060 [+0.006, +0.114] | +0.060 [+0.006, +0.114] | holds; does not shrink |
| economy_labour share gap, chatbots pooled | -0.114 [-0.179, -0.033] | -0.114 [-0.179, -0.033] | holds |

Without the 9 governance terms that overlap the on-topic filter (governance, lawmaker, legislate, legislation, legislative, legislature, oversight, regulator, regulatory); CA1 value pooled +0.079:

| group | governance share gap |
|---|---|
| Llama | +0.065 [+0.010, +0.119] |
| Qwen | +0.093 [+0.049, +0.133] |
| chatbots pooled | +0.079 [+0.032, +0.122] |

All six frames are in `h3_composition_v1_2.csv`.
