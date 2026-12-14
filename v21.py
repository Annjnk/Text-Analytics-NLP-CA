"""Lexicon v2.1 = frozen v2.0 + a BERT check on the 5 hard words. Shared by final_13, final_14 and the test scoring.

A hit of a hard word is kept only if that word's classifier says the word is used in its frame's sense here.
Everything else (the other words, the none rule, ties) is exactly as in v2.0.

Use it like this (after final_14_bert_v2_1.py has trained the classifiers):
    import v21
    labels = v21.label_texts(texts)      # one label per text: a frame or "none"
"""
import json
from pathlib import Path

import joblib
import numpy as np

from framescore import Lexicon, count_vector, find_hits_logged, nlp, norm, top_frame

SETUP_FILE = Path("dataset/final/bert_setup.json")
V20_FILE = Path("dataset/frames/frame_keywords_v2_0.json")
MODELS_FILE = Path("dataset/final/bert_v2_1_models.joblib")

_bert = {}  # the BERT model and tokenizer, loaded once on first use


def context_window(original, doc, token_start, token_end, each_side):
    # cut `each_side` words either side of a hit; return the window and where the hit is in it
    text = original if len(original) == len(doc.text) else doc.text  # keep capitals when the offsets line up
    words = [t for t in doc if any(ch.isalnum() for ch in t.text)]    # word tokens only, no punctuation
    positions = [t.i for t in words]
    first = next(k for k, i in enumerate(positions) if i >= token_start)  # first word of the hit
    last = max(k for k, i in enumerate(positions) if i < token_end)       # last word of the hit
    start = words[max(0, first - each_side)].idx                           # window start (characters)
    end_word = words[min(len(words) - 1, last + each_side)]
    end = end_word.idx + len(end_word.text)                                # window end (characters)
    hit_start = doc[token_start].idx - start                               # hit position inside the window
    hit_end = doc[token_end - 1].idx + len(doc[token_end - 1].text) - start
    return text[start:end], hit_start, hit_end


def load_bert(setup):
    # load BERT at the pinned revision (downloads it the first time)
    if not _bert:
        from transformers import AutoModel, AutoTokenizer, logging
        logging.set_verbosity_error()  # hide the "unused weights" notice when loading
        name, rev = setup["model"]["name"], setup["model"]["revision"]
        _bert["tok"] = AutoTokenizer.from_pretrained(name, revision=rev)
        _bert["model"] = AutoModel.from_pretrained(name, revision=rev, output_hidden_states=True).eval()
    return _bert["tok"], _bert["model"]


def embed(contexts, spans, setup):
    # one vector per use: mean of the last 4 layers over the word pieces of the target word
    import torch
    tok, model = load_bert(setup)
    max_tokens = setup["model"]["max_tokens"]
    vectors = []
    for text, (s, e) in zip(contexts, spans):
        enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
        ids, offsets = enc["input_ids"], enc["offset_mapping"]
        target = [k for k, (a, b) in enumerate(offsets) if a < e and b > s]  # word pieces of the target
        centre = (target[0] + target[-1]) // 2
        first = max(0, min(centre - (max_tokens - 2) // 2, len(ids) - (max_tokens - 2)))  # keep the target in the window
        window = ids[first:first + max_tokens - 2]
        target = [k - first + 1 for k in target]                                         # +1 for [CLS]
        input_ids = torch.tensor([[tok.cls_token_id] + window + [tok.sep_token_id]])
        with torch.no_grad():
            layers = model(input_ids=input_ids).hidden_states[-4:]                       # last 4 layers
        v = torch.stack(layers).mean(0)[0, target].mean(0)                               # average layers, then pieces
        vectors.append(v.numpy())
    return np.array(vectors)


def label_texts(texts, lexicon_file=V20_FILE, models_file=MODELS_FILE, return_drops=False):
    # label each text with v2.1: v2.0 hits, minus the hard-word hits the classifiers reject
    setup = json.load(open(SETUP_FILE))
    lex = Lexicon(lexicon_file)
    models = joblib.load(models_file)
    hard = set(setup["hard_words"])
    threshold = setup["classifier"]["threshold"]
    each_side = setup["model"]["context_words_each_side"]
    texts = list(texts)

    hits, log = find_hits_logged(texts, lex.matcher, lex.owner)
    docs = list(nlp.pipe([norm(t) for t in texts], batch_size=32))  # same tokens as find_hits_logged

    # every hard-word hit, with its context
    hard_hits = [(row, k) for row, h in enumerate(hits) for k, (_, term) in enumerate(h) if term in hard]
    hit_log = {}
    n = 0
    for row, h in enumerate(hits):  # the log is in the same order as the hits
        for k in range(len(h)):
            hit_log[(row, k)] = log[n]
            n += 1
    drop = set()
    if hard_hits:
        windows = [context_window(texts[r], docs[r], hit_log[(r, k)]["token_start"], hit_log[(r, k)]["token_end"], each_side)
                   for r, k in hard_hits]
        X = embed([w[0] for w in windows], [(w[1], w[2]) for w in windows], setup)
        for (r, k), x in zip(hard_hits, X):
            term = hits[r][k][1]
            if prob_frame_sense(models[term], x) < threshold:
                drop.add((r, k))  # not the frame sense: drop this hit

    labels = []
    for r, h in enumerate(hits):
        kept = [x for k, x in enumerate(h) if (r, k) not in drop]
        labels.append(top_frame(count_vector(kept, lex.frames), lex.frames, lex.none_min_hits))
    return (labels, len(drop), len(hard_hits)) if return_drops else labels


def prob_frame_sense(model, x):
    # probability that one use is the frame sense; a word with one class in training gets that class
    if isinstance(model, (int, float)):
        return float(model)
    return float(model.predict_proba(x.reshape(1, -1))[0, list(model.classes_).index(1)])
