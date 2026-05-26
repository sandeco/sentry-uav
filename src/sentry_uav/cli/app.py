"""Typer-based CLI: ``sentry-uav <command> ...`` (RF-09, RF-16).

Commands cover the full lifecycle: fetching assets, listing or clearing the
local cache, running prediction over a video or a detections JSON, and
computing metrics over a saved Result. Exit codes follow section 8 of the
spec via ``SentryError.exit_code``.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Optional

try:
    import typer
except ImportError:  # pragma: no cover
    typer = None  # type: ignore[assignment]

from sentry_uav.errors import SentryError

LOG_ENV_VAR = "SENTRY_UAV_LOG"


def _configure_logging() -> None:
    level = os.environ.get(LOG_ENV_VAR, "WARNING").upper()
    if level == "OFF":
        logging.disable(logging.CRITICAL)
        return
    logging.basicConfig(
        level=getattr(logging, level, logging.WARNING),
        format="%(asctime)s %(name)s %(levelname)s: %(message)s",
    )


def _require_typer():
    if typer is None:
        raise SentryError(
            "typer nao instalado. Instale com 'pip install typer'.",
            exit_code=2,
        )


def _build_app():
    _require_typer()
    app = typer.Typer(
        name="sentry-uav",
        no_args_is_help=True,
        help="SENTRY UAV trajectory prediction toolkit.",
        add_completion=False,
    )
    assets_app = typer.Typer(help="Manage the local asset cache.")
    app.add_typer(assets_app, name="assets")

    def _version_callback(value: bool) -> None:
        if value:
            _print_version()
            raise typer.Exit(code=0)

    @app.callback()
    def _root(
        version: bool = typer.Option(
            False,
            "--version",
            help="Show package version and ckpt hashes.",
            is_eager=True,
            callback=_version_callback,
        ),
    ) -> None:
        _configure_logging()

    @app.command("predict")
    def predict_cmd(
        video: Path = typer.Argument(..., exists=True, file_okay=True, dir_okay=False),
        out: Path = typer.Option(Path("result.json"), "--out", "-o"),
        horizon: int = typer.Option(30, "--horizon"),
        device: str = typer.Option("auto", "--device"),
        detector: str = typer.Option("yolov26-uav", "--detector"),
    ) -> None:
        """Run detection + prediction on a video file."""
        from sentry_uav.core import SentryPredictor

        predictor = SentryPredictor.from_pretrained(device=device)
        result = predictor.predict_video(
            video, detector=detector, horizon=horizon
        )
        result.to_json(out)
        typer.echo(f"Result salvo em {out}")

    @app.command("predict-detections")
    def predict_detections_cmd(
        detections: Path = typer.Argument(..., exists=True),
        fps: float = typer.Option(30.0, "--fps"),  # noqa: ARG001
        out: Path = typer.Option(Path("result.json"), "--out", "-o"),
        device: str = typer.Option("auto", "--device"),
        horizon: int = typer.Option(30, "--horizon"),
    ) -> None:
        """Run prediction from a pre-computed detections JSON."""
        from sentry_uav.core import SentryPredictor
        from sentry_uav.io.detections import load_detections

        bundle = load_detections(detections)
        predictor = SentryPredictor.from_pretrained(device=device)
        result = predictor.predict_detections(bundle, horizon=horizon)
        result.to_json(out)
        typer.echo(f"Result salvo em {out}")

    @app.command("eval")
    def eval_cmd(
        pred: Path = typer.Argument(..., exists=True),
        gt: Path = typer.Argument(..., exists=True),
        out: Path = typer.Option(Path("metrics.csv"), "--out", "-o"),
    ) -> None:
        """Compute IoU / Mahalanobis hit rates between a prediction and a GT."""
        from sentry_uav.io.detections import load_detections
        from sentry_uav.io.result import load_result

        result = load_result(pred)
        gt_bundle = load_detections(gt)
        report = _compute_eval(result, gt_bundle)
        with out.open("w", encoding="utf-8") as fh:
            fh.write("metric,value\n")
            for k, v in report.items():
                fh.write(f"{k},{v}\n")
        typer.echo(f"Metricas em {out}")
        for k, v in report.items():
            typer.echo(f"  {k}: {v:.4f}")

    @assets_app.command("fetch")
    def assets_fetch(name: str = typer.Argument(...)) -> None:
        from sentry_uav.assets import fetch_model

        paths = fetch_model(name)
        for fname, p in paths.items():
            typer.echo(f"{fname}: {p}")

    @assets_app.command("list")
    def assets_list() -> None:
        from sentry_uav.assets import list_cached

        cached = list_cached()
        if not cached:
            typer.echo("(nenhum modelo em cache)")
            return
        for cm in cached:
            typer.echo(f"{cm.name} v{cm.version}")
            for fname, p in cm.files.items():
                typer.echo(f"  {fname}: {p}")

    @assets_app.command("clear")
    def assets_clear(
        name: Optional[str] = typer.Option(None, "--name"),
    ) -> None:
        from sentry_uav.assets import clear

        removed = clear(name)
        if not removed:
            typer.echo("(nada para remover)")
        else:
            for n in removed:
                typer.echo(f"removido: {n}")

    return app


def _print_version() -> None:
    from sentry_uav.assets import list_cached
    from sentry_uav.assets.loader import _package_version

    ver = _package_version()
    print(f"sentry-uav {ver}", flush=True)
    cached = list_cached()
    for cm in cached:
        hashes = cm.sha256()
        for fname, sha in hashes.items():
            print(f"  {cm.name}/{fname}: {sha}", flush=True)


def _compute_eval(result, gt_bundle) -> dict[str, float]:
    import numpy as np

    from sentry_uav.eval.metrics import (
        iou_hit_rate,
        mahalanobis_hit_rate,
        picp,
    )

    by_frame = {d.frame: d for d in gt_bundle.detections}
    pairs = []
    for fp in result.frames:
        target_frame = fp.t0 + result.horizon
        gt = by_frame.get(target_frame)
        if gt is None:
            continue
        pairs.append((fp, gt))

    if not pairs:
        return {"iou_hit_rate": 0.0, "mahalanobis_hit_rate": 0.0, "picp_95": 0.0}

    pred_boxes = np.asarray(
        [[fp.signal.x, fp.signal.y, fp.signal.w, fp.signal.h] for fp, _ in pairs],
        dtype=np.float64,
    )
    gt_boxes = np.asarray(
        [[gt.x, gt.y, gt.w, gt.h] for _, gt in pairs], dtype=np.float64
    )
    points = np.asarray(
        [[gt.cx, gt.cy] for _, gt in pairs], dtype=np.float64
    )
    means = np.asarray(
        [[fp.probe.mu_x, fp.probe.mu_y] for fp, _ in pairs], dtype=np.float64
    )
    sigmas = np.asarray(
        [[fp.probe.sigma_x, fp.probe.sigma_y] for fp, _ in pairs], dtype=np.float64
    )
    rhos = np.asarray([fp.probe.rho for fp, _ in pairs], dtype=np.float64)

    from sentry_uav.eval.metrics import mahalanobis_squared

    d2 = mahalanobis_squared(points, means, sigmas, rhos)
    return {
        "iou_hit_rate": iou_hit_rate(pred_boxes, gt_boxes, 0.5),
        "mahalanobis_hit_rate": mahalanobis_hit_rate(points, means, sigmas, rhos),
        "picp_95": picp(d2),
        "n_pairs": float(len(pairs)),
    }


app = _build_app() if typer is not None else None  # type: ignore[assignment]


def main(argv: list[str] | None = None) -> int:
    """Entry point used by the ``sentry-uav`` console script."""
    _configure_logging()
    if typer is None:
        print(
            "typer nao instalado. Instale com 'pip install typer'.",
            file=sys.stderr,
        )
        return 2
    try:
        app(args=argv, standalone_mode=False)
        return 0
    except typer.Exit as exc:
        return int(exc.exit_code)
    except SentryError as exc:
        print(str(exc), file=sys.stderr)
        return int(exc.exit_code)
    except Exception as exc:  # noqa: BLE001
        print(f"Erro inesperado: {exc}", file=sys.stderr)
        return 1


__all__ = ["LOG_ENV_VAR", "app", "main"]
