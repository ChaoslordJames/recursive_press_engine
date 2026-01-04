#!/usr/bin/env python3
"""
Command-line interface for Markdown to XeLaTeX Publisher.
"""

import click
from pathlib import Path
import sys
import yaml

from .core.builder import PublishingPipeline
from .utils.config import load_config
from .utils.errors import PublishingError
from .utils.helpers import setup_logging


@click.group()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Configuration file",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Verbose output",
)
@click.pass_context
def cli(ctx, config, verbose):
    """Markdown to XeLaTeX Publisher"""
    ctx.ensure_object(dict)
    
    # Load configuration
    config_data = load_config(config) if config else {}
    config_data["output"]["verbose"] = verbose
    
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    setup_logging(log_level)
    
    ctx.obj["config"] = config_data
    ctx.obj["verbose"] = verbose


@cli.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--output-dir",
    "-o",
    type=click.Path(),
    default="./build",
    help="Output directory",
)
@click.option(
    "--template",
    "-t",
    default="book",
    help="Template to use",
)
@click.option(
    "--no-compile",
    is_flag=True,
    help="Skip PDF compilation",
)
@click.option(
    "--watch",
    "-w",
    is_flag=True,
    help="Watch for changes and rebuild",
)
@click.pass_context
def publish(ctx, input_file, output_dir, template, no_compile, watch):
    """Convert Markdown to PDF"""
    
    config = ctx.obj["config"]
    config["compile"] = not no_compile
    config["template"] = template
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Initialize pipeline
    pipeline = PublishingPipeline(config)
    
    if watch:
        # Watch mode
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler
        
        class ChangeHandler(FileSystemEventHandler):
            def on_modified(self, event):
                if event.src_path.endswith(".md"):
                    click.echo(f"\n📝 File changed: {Path(event.src_path).name}")
                    try:
                        result = pipeline.publish(Path(event.src_path), output_path)
                        if result["success"]:
                            click.echo("✅ Rebuilt successfully")
                        else:
                            click.echo("❌ Rebuild failed")
                    except Exception as e:
                        click.echo(f"❌ Error: {e}")
        
        handler = ChangeHandler()
        observer = Observer()
        observer.schedule(handler, ".", recursive=True)
        
        click.echo(f"👀 Watching for changes. Press Ctrl+C to stop.")
        observer.start()
        
        try:
            while True:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
        observer.join()
    else:
        # Single build
        try:
            result = pipeline.publish(Path(input_file), output_path)
            
            if result["success"]:
                click.echo(f"✅ Successfully published:")
                click.echo(f"   LaTeX: {result['tex_file']}")
                if result["pdf_file"]:
                    click.echo(f"   PDF: {result['pdf_file']}")
                
                if result["warnings"]:
                    click.echo(f"\n⚠ {len(result['warnings'])} warnings:")
                    for warning in result["warnings"][:10]:
                        click.echo(f"   - {warning}")
                    if len(result["warnings"]) > 10:
                        click.echo(f"   ... and {len(result['warnings']) - 10} more")
            else:
                click.echo("❌ Failed to publish:")
                for error in result["errors"]:
                    click.echo(f"   - {error}")
                sys.exit(1)
                
        except PublishingError as e:
            click.echo(f"❌ Publishing error: {e}")
            sys.exit(1)
        except Exception as e:
            click.echo(f"❌ Unexpected error: {e}")
            if ctx.obj["verbose"]:
                import traceback
                click.echo(traceback.format_exc())
            sys.exit(1)


@cli.command()
@click.argument("template_name")
@click.option(
    "--type",
    "-t",
    type=click.Choice(["book", "article", "report", "thesis", "letter"]),
    default="book",
    help="Template type",
)
@click.pass_context
def new_template(ctx, template_name, type):
    """Create a new template"""
    
    from .core.template_engine import TemplateEngine
    
    try:
        engine = TemplateEngine()
        template_content = engine.create_template(type, template_name)
        
        template_dir = Path("templates")
        template_dir.mkdir(exist_ok=True)
        
        template_file = template_dir / f"{template_name}.tex"
        template_file.write_text(template_content, encoding="utf-8")
        
        click.echo(f"✅ Created template: {template_file}")
        
    except Exception as e:
        click.echo(f"❌ Error creating template: {e}")
        sys.exit(1)


@cli.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Path(),
    help="Output file (default: stdout)",
)
@click.pass_context
def convert(ctx, input_file, output):
    """Convert Markdown to LaTeX only"""
    
    config = ctx.obj["config"]
    config["compile"] = False
    
    pipeline = PublishingPipeline(config)
    
    try:
        result = pipeline.publish(Path(input_file), Path("."))
        
        if result["success"]:
            if output:
                Path(output).write_text(result["latex_content"], encoding="utf-8")
                click.echo(f"✅ LaTeX saved to: {output}")
            else:
                click.echo(result["latex_content"])
        else:
            click.echo("❌ Conversion failed:")
            for error in result["errors"]:
                click.echo(f"   - {error}")
            sys.exit(1)
            
    except Exception as e:
        click.echo(f"❌ Error: {e}")
        sys.exit(1)


@cli.command()
def list_templates():
    """List available templates"""
    
    from .core.template_engine import TemplateEngine
    
    try:
        engine = TemplateEngine()
        templates = engine.list_templates()
        
        click.echo("Available templates:")
        for template in templates:
            click.echo(f"  • {template}")
            
    except Exception as e:
        click.echo(f"❌ Error: {e}")
        sys.exit(1)


@cli.command()
@click.argument("config_file", type=click.Path())
@click.pass_context
def validate_config(ctx, config_file):
    """Validate configuration file"""
    
    try:
        with open(config_file, "r") as f:
            config = yaml.safe_load(f)
        
        # Validate structure
        required_sections = ["general", "xelatex", "templates", "document"]
        for section in required_sections:
            if section not in config:
                click.echo(f"❌ Missing section: {section}")
                sys.exit(1)
        
        click.echo("✅ Configuration file is valid")
        
    except yaml.YAMLError as e:
        click.echo(f"❌ YAML error: {e}")
        sys.exit(1)
    except Exception as e:
        click.echo(f"❌ Error: {e}")
        sys.exit(1)


def main():
    """Main entry point"""
    return cli(obj={})