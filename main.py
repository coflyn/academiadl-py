import os
import sys
import time
import re
import click
import configparser
import img2pdf
import tempfile
import atexit
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.prompt import Prompt

console = Console()

def load_config():
    config = configparser.RawConfigParser()
    config.read('config.ini')
    defaults = {
        'output': None,
        'width': 1920,
        'delay': 2.0,
        'headless': True,
        'user_agent': "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    }
    if 'SETTINGS' in config:
        settings = config['SETTINGS']
        defaults['output'] = settings.get('output', None) or None
        defaults['width'] = int(settings.get('width', 1920))
        defaults['delay'] = float(settings.get('delay', 2.0))
        defaults['headless'] = settings.getboolean('headless', True)
        defaults['user_agent'] = settings.get('user_agent', defaults['user_agent'])
    return defaults

def parse_page_selection(selection_str, total_pages):
    selection_str = selection_str.lower().strip()
    
    if selection_str == 'all' or not selection_str:
        return list(range(total_pages))
    
    selected_indices = set()
    
    try:
        parts = [p.strip() for p in selection_str.split(',')]
        
        for part in parts:
            if '-' in part:
                start, end = map(int, part.split('-'))
                if start < 1 or end > total_pages or start > end:
                    raise ValueError(f"Range {start}-{end} is out of document bounds (1-{total_pages}).")
                for i in range(start - 1, end):
                    selected_indices.add(i)
            else:
                p_num = int(part)
                if p_num < 1 or p_num > total_pages:
                    raise ValueError(f"Page number {p_num} is out of document bounds (1-{total_pages}).")
                selected_indices.add(p_num - 1)
        
        return sorted(list(selected_indices))
        
    except ValueError as e:
        if "out of document bounds" in str(e):
            raise e
        raise ValueError("Invalid format. Use 'all', a single number (e.g. 3), or range (e.g. 1-10).")

@click.command()
@click.argument('url', required=False)
@click.option('--output', '-o', help='Output filename')
@click.option('--pages', '-p', help='Page range (e.g. "all", "3", or "1-10")')
def main(url, output, pages):
    config_settings = load_config()
    
    if not url:
        url = Prompt.ask("[bold cyan]Input Academia URL[/bold cyan]")
        
    final_output = output if output is not None else config_settings['output']

    console.print(f"\n[bold magenta]academiadl-py[/bold magenta] | [dim]Simple Academia Downloader[/dim]\n", justify="center")

    temp_dir_obj = tempfile.TemporaryDirectory(prefix="academiadl_")
    temp_dir = temp_dir_obj.name
    atexit.register(temp_dir_obj.cleanup)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config_settings['headless'])
        context = browser.new_context(
            viewport={'width': config_settings['width'], 'height': 1080},
            user_agent=config_settings['user_agent']
        )
        page = context.new_page()

        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                console=console
            ) as progress:
                
                scan_task = progress.add_task("[cyan]Loading Academia page...", total=None)
                page.goto(url, wait_until="domcontentloaded", timeout=90000)
                
                page.add_style_tag(content="""
                    div[class*='modal'], div[class*='upsell'], div[class*='auth'], 
                    div[class*='overlay'], div[class*='backdrop'], div[class*='mask'],
                    [class*='work-cover'], [class*='upsell-banner'], [class*='bottom-banner'], 
                    #react-modal, .ds-signup-banner, .ds-work-card--button-container, 
                    .header--container, .outline--container, .safe-below-fold--related-works,
                    .share-and-save-buttons, .outline--wrapper,
                    .core-metadata-header, #CORE_HEADER, [id*='CORE'],
                    [class*='viewer-controls'], [class*='floating'], [class*='sticky'],
                    [id*='controls'], .ds-viewer-controls, .ds-document-viewer-controls,
                    header, footer, nav, aside, .js-main-nav, [class*='fb_'], dialog { 
                        display: none !important; 
                        visibility: hidden !important;
                        opacity: 0 !important;
                        pointer-events: none !important;
                        height: 0 !important;
                        margin: 0 !important;
                        position: absolute !important;
                        top: -9999px !important;
                    }
                    
                    html, body, .main-content--container, .ds-document-viewer-container, 
                    .safe-loswp--grid-container, .document-viewer { 
                        background: white !important; 
                        background-color: white !important; 
                        overflow: visible !important; 
                    }
                    
                    *::backdrop, *::before, *::after { 
                        background: none !important; 
                        background-color: transparent !important; 
                        display: none !important; 
                    }
                    
                    .outer_page, .ds-work-page, [id*='outer_page'] { 
                        margin: 0 auto 15px auto !important; 
                        box-shadow: none !important; 
                        border: none !important; 
                        background: white !important;
                    }
                """)
                
                try:
                    gate_button = page.locator('.js-tc-loswp--continue-reading-button--work-card, button:has-text("See full PDF"), .ds-work-cover--cta')
                    if gate_button.count() > 0:
                        gate_button.first.click(force=True)
                        time.sleep(2)
                        
                        close_modal_btn = page.locator('.ds2-5-modal__close-button, [aria-label="Close"], .modal-close')
                        if close_modal_btn.count() > 0:
                            close_modal_btn.first.click()
                            time.sleep(2)
                except Exception:
                    pass

                try:
                    page.wait_for_selector(".outer_page, .ds-work-page, [id*='outer_page']", timeout=15000)
                except PlaywrightTimeoutError:
                    for _ in range(3):
                        page.mouse.wheel(0, 1000)
                        time.sleep(1)
                    try:
                        page.wait_for_selector(".outer_page, .ds-work-page, [id*='outer_page']", timeout=15000)
                    except PlaywrightTimeoutError:
                        pass
                
                page_elements = page.locator(".outer_page, .ds-work-page, [id*='outer_page']")
                page_count = page_elements.count()
                title = re.sub(r'[<>:"/\\|?*]', '', page.title().split(" - Academia.edu")[0]).strip('. ')
                if not title:
                    title = "Academia_Doc"
                
                progress.remove_task(scan_task)
                
            console.print(f"[dim]Title:[/dim]          [bold white]{title}[/bold white]")
            console.print(f"[dim]Total Pages:[/dim]     [bold cyan]{page_count}[/bold cyan]")

            selected_pages_str = pages
            if not selected_pages_str:
                selected_pages_str = Prompt.ask(
                    "\n[bold yellow]Select Pages[/bold yellow] [dim](example: all, 5, or 1-10)[/dim]", 
                    default="all"
                )
            
            try:
                page_indices = parse_page_selection(selected_pages_str, page_count)
            except ValueError as e:
                console.print(f"[red]Error:[/red] {str(e)}")
                sys.exit(1)
            
            num_selected = len(page_indices)
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                console=console
            ) as progress:
                dl_task = progress.add_task("[green]Downloading pages...", total=num_selected)
                local_images = []

                for i in page_indices:
                    target_page = page_elements.nth(i)
                    target_page.scroll_into_view_if_needed()
                    
                    try:
                        page.wait_for_function(
                            "(idx) => { const p = document.querySelectorAll('.outer_page, .ds-work-page')[idx]; return p && p.offsetHeight > 100; }",
                            arg=i, timeout=5000
                        )
                    except PlaywrightTimeoutError:
                        pass
                        
                    time.sleep(config_settings['delay']) 
                    img_path = os.path.join(temp_dir, f"p{i:03d}.png")
                    target_page.screenshot(path=img_path)
                    local_images.append(img_path)
                    progress.advance(dl_task)

                pdf_task = progress.add_task("[yellow]Saving to PDF file...", total=100)
                output_file = final_output or f"{title}.pdf"
                if not output_file.lower().endswith(".pdf"): output_file += ".pdf"
                
                if selected_pages_str.lower() != "all":
                    clean_range = selected_pages_str.replace(' ', '')
                    output_file = f"{os.path.splitext(output_file)[0]}_[{clean_range}].pdf"

                if not os.path.isabs(output_file) and not os.path.dirname(output_file):
                    os.makedirs("output", exist_ok=True)
                    output_file = os.path.join("output", output_file)

                with open(output_file, "wb") as f:
                    f.write(img2pdf.convert(local_images))
                
                progress.update(pdf_task, completed=100)
                time.sleep(0.5)

            console.print(f"\n[bold green]Success![/bold green] Saved as: [white]{output_file}[/white]")

        except Exception as e:
            console.print(f"\n[red]Failed: {str(e)}[/red]")
        finally:
            browser.close()
            try:
                temp_dir_obj.cleanup()
                atexit.unregister(temp_dir_obj.cleanup)
            except Exception:
                pass

if __name__ == "__main__":
    main()