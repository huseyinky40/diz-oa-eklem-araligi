"""File locations that depend on the OAI visit (V00 baseline, V01 12-month and V06 48-month follow-up).

V00 values are the historical paths of scripts 03-10; follow-up visits never share a path with another visit.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_VISITS = {
    "V00": {"images": "data/processed/images_v00.csv", "crops": "data/processed/knee_crops_v00",
            "thumbs": "data/processed/knee_crops_v00_thumbs", "crop_table": "data/processed/knee_crops_v00.csv",
            "crop_qc": "reports/crop_qc", "side_qc": "reports/side_qc",
            "verification": "data/manifests/xray_archive_verification.csv",
            "dicom": "data/interim/xray_dicom_v00", "manifest": "data/manifests/baseline_bpa_knee_manifest.csv"},
    "V06": {"images": "data/processed/images_v06.csv", "crops": "data/processed/knee_crops_v06",
            "thumbs": "data/processed/knee_crops_v06_thumbs", "crop_table": "data/processed/knee_crops_v06.csv",
            "crop_qc": "reports/crop_qc_v06", "side_qc": "reports/side_qc_v06",
            "verification": "data/manifests/xray_archive_verification_v06.csv",
            "dicom": "data/interim/xray_dicom_v06", "manifest": "data/manifests/v06_bpa_knee_manifest.csv"},
    "V01": {"images": "data/processed/images_v01.csv", "crops": "data/processed/knee_crops_v01",
            "thumbs": "data/processed/knee_crops_v01_thumbs", "crop_table": "data/processed/knee_crops_v01.csv",
            "crop_qc": "reports/crop_qc_v01", "side_qc": "reports/side_qc_v01",
            "verification": "data/manifests/xray_archive_verification_v01.csv",
            "dicom": "data/interim/xray_dicom_v01", "manifest": "data/manifests/v01_bpa_knee_manifest.csv"},
}


def visit_paths(visit: str) -> dict:
    """Absolute paths for a visit; KeyError for a visit that has no images here."""
    return {k: os.path.join(ROOT, v) for k, v in _VISITS[visit].items()}
