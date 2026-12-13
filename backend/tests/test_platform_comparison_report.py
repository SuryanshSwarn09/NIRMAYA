"""Test suite for Phase 8: National Health Platform Comparative Benchmark & Deep Architectural Report.

Validates that the comprehensive comparative analysis report (docs/reports/)
and the interactive in-app comparison viewer (frontend/src/components/clinical/)
rigorously benchmark NIRMAYA against Apollo 24/7, Aarogya Setu, eSanjeevani, CoWIN,
and the official ABDM ABHA App across 10 architectural and clinical dimensions.
"""

from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = REPO_ROOT / "docs"
FRONTEND_DIR = REPO_ROOT / "frontend"


def test_comparative_report_file_exists():
    """Verify unified master comparative report exists cleanly and superseded comparison docs are removed."""
    report_path = DOCS_DIR / "reports" / "nirmaya-comprehensive-comparative-analysis.md"
    assert report_path.exists(), "Master comparative report must exist at docs/reports/nirmaya-comprehensive-comparative-analysis.md"
    legacy_md = DOCS_DIR / "reports" / "nirmaya-vs-apollo-aarogyasetu-comparative-analysis.md"
    legacy_docx = DOCS_DIR / "reports" / "nirmaya-vs-apollo-aarogyasetu-comparative-analysis.docx"
    assert not legacy_md.exists(), "Legacy comparison markdown should be consolidated and removed"
    assert not legacy_docx.exists(), "Legacy comparison docx should be consolidated and removed"
    content = report_path.read_text(encoding="utf-8")
    assert len(content) > 15000, "Consolidated report must combine all benchmarks (>15,000 characters)"
    assert "nirmaya-portal-hero.png" in content, "Must embed top portal screenshot hero visual"


def test_comparative_report_platform_coverage():
    """Verify all Indian DPI & Global EMR benchmark platforms are evaluated cleanly."""
    report_path = DOCS_DIR / "reports" / "nirmaya-comprehensive-comparative-analysis.md"
    content = report_path.read_text(encoding="utf-8")

    for platform in ("NIRMAYA", "Apollo 24/7", "Aarogya Setu", "eSanjeevani", "CoWIN", "ABDM", "ABHA", "OpenMRS", "Bahmni", "Epic Systems", "Medplum"):
        assert platform in content, f"Consolidated comparison must evaluate {platform}"


def test_comparative_report_ten_dimensions():
    """Verify all 10 architectural dimensions, reconciled metrics, and audited license rules hold."""
    report_path = DOCS_DIR / "reports" / "nirmaya-comprehensive-comparative-analysis.md"
    content = report_path.read_text(encoding="utf-8")

    # Dimension 1: Topology
    assert "Topology" in content or "Federated" in content
    # Dimension 2: Privacy / DPDP
    assert "DPDP Act 2023" in content
    assert "Section 9" in content or "Sec 9" in content
    # Dimension 3: Cryptography & reconciled pipeline sum
    assert "Fidelius" in content or "Curve25519" in content
    assert "AES-256-GCM" in content
    assert "SHA-256" in content
    assert "11.10 ms" in content and "7.14 ms" in content
    # Dimension 4: Interoperability & audited accuracy
    assert "HL7 FHIR" in content
    assert "SNOMED" in content
    assert "LOINC" in content
    assert "Complete Bijective" not in content
    assert "MIT / AGPL" not in content
    # Dimension 5: Clinical Velocity
    assert "45-Second" in content or "45s" in content
    assert "Break-The-Glass" in content or "BTG" in content
    # Dimension 6: Identity
    assert "Verhoeff" in content
    assert "DigiLocker" in content
    assert "Aadhaar" in content
    # Dimension 7: Telemedicine
    assert "WebRTC" in content
    assert "SQLite" in content or "Offline" in content
    # Dimension 8: Pathology
    assert "NABL" in content or "ISO 15189" in content
    # Dimension 9: LGD Governance
    assert "Local Government Directory" in content or "LGD" in content
    assert "ltree" in content
    # Dimension 10: Accessibility
    assert "GIGW 3.0" in content
    # Quantitative 10-Dimension & 7-Axis Radar coverage
    assert "9.87 / 10" in content
    assert "D10" in content


def test_comparative_report_extended_ten_systems():
    """Verify non-destructive Part VI adds 10 additional market & global platforms alongside untouched Parts I-V."""
    report_path = DOCS_DIR / "reports" / "nirmaya-comprehensive-comparative-analysis.md"
    content = report_path.read_text(encoding="utf-8")

    assert "# Part VI: Extended Market & Global Comparison" in content
    for platform in (
        "Practo",
        "Tata 1mg",
        "Eka Care",
        "e-Hospital (NIC)",
        "IDSP IHIP",
        "Oracle Health",
        "OpenEMR",
        "GNU Health",
        "HAPI FHIR",
        "My Health Record",
        "UK NHS App",
    ):
        assert platform in content, f"Part VI extended comparison must evaluate {platform}"


def test_frontend_comparison_component():
    """Verify PlatformComparisonViewerCard.tsx exists, exports profiles, and includes clean Cal.com styling."""
    component_path = FRONTEND_DIR / "src" / "components" / "clinical" / "PlatformComparisonViewerCard.tsx"
    assert component_path.exists(), "PlatformComparisonViewerCard.tsx must exist"
    content = component_path.read_text(encoding="utf-8")

    assert "PLATFORM_PROFILES" in content
    assert "DIMENSION_DATA" in content
    assert "Apollo 24/7" in content
    assert "Aarogya Setu" in content
    assert "eSanjeevani" in content
    assert "CoWIN" in content
    assert "ABDM ABHA App" in content
    assert "border-[#d1d5db]" in content, "Must use Cal.com solid hairline card border"


def test_frontend_exports_and_admin_mount():
    """Verify PlatformComparisonViewerCard is exported from clinical index and mounted in /admin."""
    index_path = FRONTEND_DIR / "src" / "components" / "clinical" / "index.ts"
    assert "PlatformComparisonViewerCard" in index_path.read_text(encoding="utf-8")

    admin_path = FRONTEND_DIR / "src" / "app" / "admin" / "page.tsx"
    admin_content = admin_path.read_text(encoding="utf-8")
    assert "PlatformComparisonViewerCard" in admin_content
    assert "<PlatformComparisonViewerCard />" in admin_content
