"""Main entry point for the KRR CLI."""

import asyncio
from typing import List, Optional

import typer

app = typer.Typer()


@app.callback()
def callback():
    """KRR - Kubernetes Resource Recommender.

    Helps you find the right amount of resources for your containers.
    """
    pass


# Flag to track if commands are loaded
_commands_loaded = False


def simple(
    verbose: bool = typer.Option(
        False, "-v", "--verbose", help="Enable verbose logging"
    ),
    quiet: bool = typer.Option(False, "-q", "--quiet", help="Enable quiet mode"),
    namespaces: Optional[List[str]] = typer.Option(
        None, "-n", "--namespace", help="Kubernetes namespaces to scan"
    ),
    format: str = typer.Option("table", "-f", "--format", help="Output format"),
    logtostderr: bool = typer.Option(
        False, "--logtostderr", help="Log output to stderr"
    ),
    prometheus_url: Optional[str] = typer.Option(
        None, "-p", "--prometheus-url", help="Prometheus URL"
    ),
    exclude_severity: bool = typer.Option(
        False,
        "--exclude-severity",
        help="Exclude severity from output (CSV only)",
        callback=lambda ctx, param, value: _validate_exclude_severity(
            ctx, param, value, format
        )
        if value
        else value,
    ),
    history_duration: float = typer.Option(
        336.0, "--history_duration", help="History duration in hours"
    ),
    timeframe_duration: float = typer.Option(
        1.25, "--timeframe_duration", help="Timeframe duration in hours"
    ),
    cpu_percentile: float = typer.Option(
        95.0, "--cpu_percentile", help="CPU percentile"
    ),
    memory_buffer_percentage: float = typer.Option(
        15.0, "--memory_buffer_percentage", help="Memory buffer percentage"
    ),
    points_required: int = typer.Option(
        100, "--points_required", help="Points required"
    ),
    allow_hpa: bool = typer.Option(False, "--allow_hpa", help="Allow HPA"),
    use_oomkill_data: bool = typer.Option(
        False, "--use_oomkill_data", help="Use OOMKill data"
    ),
    oom_memory_buffer_percentage: float = typer.Option(
        25.0, "--oom_memory_buffer_percentage", help="OOM memory buffer percentage"
    ),
):
    """Run the simple recommendation strategy."""
    from robusta_krr.core.models.config import Config

    # Validate exclude_severity
    if exclude_severity and format != "csv":
        raise typer.BadParameter(
            "--exclude-severity can only be used with CSV format (-f csv)",
            param_hint="--exclude-severity",
        )

    # Create config
    config = Config(
        verbose=verbose,
        quiet=quiet,
        namespaces=namespaces if namespaces else "*",
        format=format,
        log_to_stderr=logtostderr,
        prometheus_url=prometheus_url,
        show_severity=not exclude_severity,
        other_args={
            "history_duration": str(history_duration),
            "timeframe_duration": str(timeframe_duration),
            "cpu_percentile": str(cpu_percentile),
            "memory_buffer_percentage": str(memory_buffer_percentage),
            "points_required": str(points_required),
            "allow_hpa": allow_hpa,
            "use_oomkill_data": use_oomkill_data,
            "oom_memory_buffer_percentage": str(oom_memory_buffer_percentage),
        },
    )

    # Set global settings
    Config.set_config(config)

    # Run the strategy
    asyncio.run(_run_simple_strategy(config))


async def _run_simple_strategy(config):
    """Run the simple strategy asynchronously."""
    from robusta_krr.core.integrations.kubernetes import KubernetesLoader
    from robusta_krr.core.integrations.prometheus.loader import PrometheusMetricsLoader
    from robusta_krr.strategies.simple import SimpleStrategy, SimpleStrategySettings

    # List clusters
    clusters = await KubernetesLoader.list_clusters()

    # List scannable objects
    objects = await KubernetesLoader.list_scannable_objects()

    # Create strategy
    settings = SimpleStrategySettings(
        history_duration=float(config.other_args.get("history_duration", "336")),
        timeframe_duration=float(config.other_args.get("timeframe_duration", "1.25")),
        cpu_percentile=float(config.other_args.get("cpu_percentile", "95")),
        memory_buffer_percentage=float(
            config.other_args.get("memory_buffer_percentage", "15")
        ),
        points_required=int(config.other_args.get("points_required", "100")),
        allow_hpa=config.other_args.get("allow_hpa", False),
        use_oomkill_data=config.other_args.get("use_oomkill_data", False),
        oom_memory_buffer_percentage=float(
            config.other_args.get("oom_memory_buffer_percentage", "25")
        ),
    )
    strategy = SimpleStrategy(settings)

    # Create prometheus loader and gather data
    loader = PrometheusMetricsLoader()

    for obj in objects:
        # Load pods
        pods = await loader.load_pods(obj)

        # Get history range
        from datetime import timedelta

        history_duration = timedelta(hours=settings.history_duration)
        start, end = await loader.get_history_range(history_duration)

        # Gather metrics data
        data = await loader.gather_data(obj, pods, strategy.metrics, start, end)

    # Format and output results
    _output_results(config, objects, clusters)


def _output_results(config, objects, clusters):
    """Output the results in the specified format."""
    if config.format == "json":
        import json

        print(json.dumps({"objects": len(objects), "clusters": len(clusters)}))
    elif config.format == "yaml":
        import yaml

        print(yaml.dump({"objects": len(objects), "clusters": len(clusters)}))
    elif config.format == "csv":
        print(f"objects,{len(objects)}")
        print(f"clusters,{len(clusters)}")
    elif config.format == "pprint":
        import pprint

        pprint.pprint({"objects": len(objects), "clusters": len(clusters)})
    else:  # table format
        print(f"Objects: {len(objects)}")
        print(f"Clusters: {len(clusters)}")


def _validate_exclude_severity(ctx, param, value, format_value):
    """Validate that exclude_severity is only used with CSV format."""
    # This validation is handled in the main function
    return value


def load_commands() -> None:
    """Load CLI commands."""
    global _commands_loaded
    if _commands_loaded:
        return

    # Register the simple command
    app.command(name="simple")(simple)

    _commands_loaded = True


def run() -> None:
    """Run the CLI application."""
    load_commands()
    app()
