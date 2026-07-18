from __future__ import annotations

import unittest
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class UIParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.elements.append((tag, dict(attrs)))


class StaticUIContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        cls.javascript = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        cls.css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        cls.parser = UIParser()
        cls.parser.feed(cls.html)

    def test_ids_are_unique_and_required_landmarks_exist(self) -> None:
        ids = [attrs["id"] for _, attrs in self.parser.elements if attrs.get("id")]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("main-content", ids)
        self.assertIn("learnView", ids)
        self.assertIn("instructorView", ids)
        self.assertIn("workspace", ids)
        self.assertIn("learningPath", ids)
        self.assertIn("nextStep", ids)

    def test_static_form_controls_have_labels_and_buttons_have_types(self) -> None:
        label_targets = {attrs.get("for") for tag, attrs in self.parser.elements if tag == "label"}
        controls = {
            attrs.get("id")
            for tag, attrs in self.parser.elements
            if tag in {"input", "textarea"} and attrs.get("id")
        }
        self.assertTrue(controls.issubset(label_targets))
        for tag, attrs in self.parser.elements:
            if tag == "button":
                self.assertEqual("button", attrs.get("type"))

    def test_assets_are_local_and_learning_status_is_announced(self) -> None:
        asset_urls = [
            attrs.get("href") or attrs.get("src")
            for tag, attrs in self.parser.elements
            if tag in {"link", "script"}
        ]
        self.assertTrue(all(url and url.startswith("/") for url in asset_urls))
        self.assertNotIn("http://", self.html)
        self.assertNotIn("https://", self.html)
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn('aria-current="step"', self.html)

    def test_accessibility_and_narrow_viewport_styles_are_present(self) -> None:
        self.assertIn("@media (prefers-reduced-motion: reduce)", self.css)
        self.assertIn("@media (forced-colors: active)", self.css)
        self.assertIn("@media (max-width: 22rem)", self.css)
        self.assertIn("min-width: 20rem", self.css)
        self.assertIn(":focus-visible", self.css)

    def test_hosted_boundary_and_resilient_states_are_visible(self) -> None:
        self.assertIn("READ-ONLY DEMO", self.javascript)
        self.assertIn("Hosted safety mode", self.javascript)
        self.assertIn("navigator.onLine", self.javascript)
        self.assertIn("AbortController", self.javascript)
        self.assertIn("aria-invalid", self.javascript)

    def test_completed_learning_exposes_signed_practice_evidence_download(self) -> None:
        self.assertIn('id="exportPortfolio"', self.html)
        self.assertIn("/portfolio`, {method: 'POST'}", self.javascript)
        self.assertIn("not an accredited credential", self.html)

    def test_learning_continuity_and_recommendations_are_visible(self) -> None:
        self.assertIn("booklab.learning-journal.v1", self.javascript)
        self.assertIn("Saved in this browser", self.javascript)
        self.assertIn("/api/v1/pathways/recommendations", self.javascript)
        self.assertIn("renderLearningPath", self.javascript)
        self.assertIn("Resume lab", self.javascript)
        self.assertIn("Progress and drafts stay in this browser", self.javascript)


if __name__ == "__main__":
    unittest.main()
