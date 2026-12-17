import numpy as np
import pytest

from ecoresolve.landsat import (apply_band_p3, apply_index_p3, clear_mask, harmonize_scene_indices,
                                radsat_mask, reflectance, sensor_band_numbers)


def test_reflectance_scaling_and_nodata():
    dn = np.array([0, 7273, 43636, 10000], dtype=np.uint16)
    sr = reflectance(dn)
    assert np.isnan(sr[0])
    assert sr[1] == pytest.approx(7273 * 2.75e-5 - 0.2, abs=1e-6)
    assert sr[3] == pytest.approx(0.075, abs=1e-6)


def test_clear_mask_bits():
    clear = 1 << 6
    assert clear_mask(np.array([clear]))[0]
    for bit in (0, 1, 2, 3, 4, 5, 7):  # fill (incl. SLC-off), dilated cloud, cirrus, cloud, shadow, snow, water
        assert not clear_mask(np.array([clear | (1 << bit)]))[0]
    # confidence bits alone (8-15) do not exclude a pixel
    assert clear_mask(np.array([clear | (1 << 8) | (1 << 10)]))[0]


def test_radsat_band_numbers_differ_by_sensor():
    assert sensor_band_numbers("landsat-7")["swir1"] == 5
    assert sensor_band_numbers("landsat-8")["swir1"] == 6
    # OLI red = band 4 -> bit 3 ; for ETM+ bit 3 is NIR (band 4)
    assert not radsat_mask(np.array([1 << 3]), "landsat-8")[0]
    assert not radsat_mask(np.array([1 << 3]), "landsat-7")[0]
    # OLI coastal band 1 saturation (bit 0) does not affect red/NIR/SWIR1
    assert radsat_mask(np.array([1 << 0]), "landsat-8")[0]
    assert not radsat_mask(np.array([1 << 11]), "landsat-9")[0]  # occlusion


def test_oli_is_unchanged_and_etm_is_transformed():
    x = np.array([0.2, 0.5, 0.8], dtype="float32")
    np.testing.assert_array_equal(apply_index_p3(x, "ndvi", "landsat-8"), x)
    np.testing.assert_array_equal(apply_index_p3(x, "ndvi", "landsat-9"), x)
    y = apply_index_p3(x, "ndvi", "landsat-7")
    # Table 1 I-P3: 0.0055 + 1.2289x - 0.3197x^2 + 0.0575x^3
    expected = 0.0055 + 1.2289 * x - 0.3197 * x ** 2 + 0.0575 * x ** 3
    np.testing.assert_allclose(y, expected, rtol=1e-5)
    # the published mean OLI-ETM+ NDVI difference is positive (+0.0314): correction raises typical NDVI
    assert (y > x).all()


def test_harmonisation_is_monotonic_over_valid_range():
    x = np.linspace(-0.2, 0.95, 500)
    y = apply_index_p3(x, "ndvi", "landsat-5")
    assert np.all(np.diff(y) > 0)  # preserves ordering, hence temporal ranks
    for band in ("red", "nir", "swir1"):
        sr = np.linspace(0.0, 0.6, 500)
        assert np.all(np.diff(apply_band_p3(sr, band, "landsat-7")) > 0), band


def test_scene_indices_methods():
    red, nir, sw = (np.array([0.05, 0.10]), np.array([0.35, 0.30]), np.array([0.20, 0.25]))
    none = harmonize_scene_indices(red, nir, sw, "landsat-7", method="none")
    p3 = harmonize_scene_indices(red, nir, sw, "landsat-7", method="jensen_p3")
    oli = harmonize_scene_indices(red, nir, sw, "landsat-8", method="jensen_p3")
    np.testing.assert_allclose(none["ndvi"], (nir - red) / (nir + red), rtol=1e-6)
    assert not np.allclose(p3["ndmi"], none["ndmi"])
    np.testing.assert_allclose(oli["ndmi"], (nir - sw) / (nir + sw), rtol=1e-6)
    with pytest.raises(ValueError):
        harmonize_scene_indices(red, nir, sw, "landsat-7", method="bogus")
