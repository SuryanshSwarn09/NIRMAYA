"""Phase 18 regression guards: Indian OPD formulary, repeat Rx templates, and bilingual EN/HI print sheet."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RX_PAD = ROOT / "frontend" / "src" / "components" / "clinical" / "PrescriptionAuthoringPad.tsx"
CATALOG = ROOT / "frontend" / "src" / "components" / "clinical" / "MedicationCatalogBrowser.tsx"
BILINGUAL = ROOT / "frontend" / "src" / "lib" / "bilingualRxPrint.ts"


def test_formulary_uses_indian_brands_and_drops_us_only_names():
    rx_src = RX_PAD.read_text(encoding="utf-8")
    cat_src = CATALOG.read_text(encoding="utf-8")

    for brand in ("Dolo-650", "Pan-40", "Glycomet", "Mox", "Atorva", "Azithral", "Telma", "Montair-LC", "Ecosprin"):
        assert brand in rx_src, f"Missing Indian brand '{brand}' in PrescriptionAuthoringPad.tsx"

    for us_brand in ("Lipitor", "Glucophage", "Protonix", "Amoxil", "Synthroid", "Ventolin", "Micardis", "Zithromax", "Norvasc", "Zestril", "ProAir HFA"):
        assert us_brand not in rx_src, f"US brand '{us_brand}' still in PrescriptionAuthoringPad.tsx"
        assert us_brand not in cat_src, f"US brand '{us_brand}' still in MedicationCatalogBrowser.tsx"


def test_no_hardcoded_fake_signature_hash_and_repeat_templates_present():
    rx_src = RX_PAD.read_text(encoding="utf-8")
    assert "a4f89b1c2e1f3a718cbe268ab93ccc988a11e583b1c2e17f83b1657ff1fc53b9" not in rx_src
    assert "REPEAT_RX_TEMPLATES" in rx_src
    assert "openBilingualRxPrint" in rx_src


def test_bilingual_rx_print_helper_has_escaping_ist_and_devanagari():
    src = BILINGUAL.read_text(encoding="utf-8")
    assert "escapeHtml" in src
    assert "Asia/Kolkata" in src
    assert "सुबह" in src and "दोपहर" in src and "रात" in src
    assert "1-0-1" in src and "1-1-1" in src and "0-0-1" in src
    assert "Unsigned draft" in src
