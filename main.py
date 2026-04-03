import os
import sys
import time
import re
import click
import configparser
import img2pdf
from playwright.sync_api import sync_playwright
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

@click.command()
@click.argument('url', required=False)
@click.option('--output', '-o', help='Output filename')
def main(url, output):
    config_settings = load_config()
    
    if not url:
        url = Prompt.ask("[bold cyan]Input Academia URL[/bold cyan]")
        
    final_output = output if output is not None else config_settings['output']

    console.print(f"\n[bold magenta]academiadl-py[/bold magenta] | [dim]Simple Academia Downloader[/dim]\n", justify="center")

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
                except:
                    pass

                try:
                    page.wait_for_selector(".outer_page, .ds-work-page, [id*='outer_page']", timeout=15000)
                except:
                    for _ in range(3):
                        page.mouse.wheel(0, 1000)
                        time.sleep(1)
                    page.wait_for_selector(".outer_page, .ds-work-page, [id*='outer_page']", timeout=15000)
                
                pages = page.locator(".outer_page, .ds-work-page, [id*='outer_page']")
                page_count = pages.count()
                title = page.title().split(" - Academia.edu")[0].strip() or "Academia_Doc"
                
                progress.remove_task(scan_task)
                console.print(f"[dim]Title:[/dim]          [bold white]{title}[/bold white]")
                console.print(f"[dim]Total Pages:[/dim]     [bold cyan]{page_count}[/bold cyan]")

                temp_dir = f".tmp_ap_{int(time.time())}"
                if not os.path.exists(temp_dir): os.makedirs(temp_dir)
                
                dl_task = progress.add_task("[green]Downloading pages...", total=page_count)
                local_images = []

                for i in range(page_count):
                    target_page = pages.nth(i)
                    target_page.scroll_into_view_if_needed()
                    
                    try:
                        page.wait_for_function(
                            "(idx) => { const p = document.querySelectorAll('.outer_page, .ds-work-page')[idx]; return p && p.offsetHeight > 100; }",
                            arg=i, timeout=5000
                        )
                    except:
                        pass
                        
                    time.sleep(config_settings['delay']) 
                    img_path = os.path.join(temp_dir, f"p{i:03d}.png")
                    target_page.screenshot(path=img_path)
                    local_images.append(img_path)
                    progress.advance(dl_task)

                pdf_task = progress.add_task("[yellow]Saving to PDF file...", total=100)
                clean_title = "".join([c for c in title if c.isalnum() or c in (' ', '-', '_')]).strip()
                output_file = final_output or f"{clean_title}.pdf"
                if not output_file.lower().endswith(".pdf"): output_file += ".pdf"

                with open(output_file, "wb") as f:
                    f.write(img2pdf.convert(local_images))
                
                progress.update(pdf_task, completed=100)
                time.sleep(0.5)

            console.print(f"\n[bold green]Success![/bold green] Saved as: [white]{output_file}[/white]")

        except Exception as e:
            console.print(f"\n[red]Failed: {str(e)}[/red]")
        finally:
            browser.close()
            if 'temp_dir' in locals() and os.path.exists(temp_dir):
                for f in os.listdir(temp_dir): os.remove(os.path.join(temp_dir, f))
                os.rmdir(temp_dir)

if __name__ == "__main__":
    main()