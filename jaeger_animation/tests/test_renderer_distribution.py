"""A clean checkout/wheel must contain the browser's runtime dependencies."""
from pathlib import Path


def test_live_renderer_includes_three_distribution():
    web = Path(__file__).resolve().parents[1] / 'avatar/web'
    for name in ('three.core.js', 'three.module.js', 'three.webgpu.js', 'three.tsl.js'):
        assert (web / 'vendor/three/build' / name).stat().st_size > 1000
    assert 'class JaegerHead' in (web / 'render-jaeger-head.js').read_text()
