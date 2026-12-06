from ml.train import build_pipeline, top_words

TEXTS = [
    "earn money from home pay registration fee",
    "pay registration fee earn money daily",
    "software engineer python team full time",
    "python developer full time office team",
] * 5
LABELS = [1, 1, 0, 0] * 5

def test_pipeline_learns_a_tiny_dataset():
    model = build_pipeline().fit(TEXTS, LABELS)
    fake, real = model.predict_proba(["pay registration fee", "python developer team"])[:, 1]
    assert fake > 0.5 > real

def test_probabilities_are_between_0_and_1():
    model = build_pipeline().fit(TEXTS, LABELS)
    proba = model.predict_proba(["anything at all"])[:, 1]
    assert 0.0 <= proba[0] <= 1.0

def test_top_words_point_the_right_way():
    model = build_pipeline().fit(TEXTS, LABELS)
    fake_words, real_words = top_words(model, n=3)
    assert any("fee" in w or "earn" in w or "registration" in w for w in fake_words)
    assert any("python" in w or "team" in w or "full" in w for w in real_words)