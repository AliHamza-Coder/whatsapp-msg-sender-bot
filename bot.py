import asyncio
import os
import time
import sys
import json
import re
import random
from playwright.async_api import async_playwright

# --- CONFIGURATION ---
USER_DATA_DIR = os.path.join(os.getcwd(), "whatsapp_session")
STATE_FILE = "state.json"
SELECTORS_FILE = "selectors.json"
TAGS_FILE = "tags.json"

def load_selectors():
    try:
        with open(SELECTORS_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading selectors: {e}")
        return {}

def load_tags():
    if os.path.exists(TAGS_FILE):
        with open(TAGS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_tags(tags):
    with open(TAGS_FILE, 'w') as f:
        json.dump(tags, f, indent=4)

SELECTORS = load_selectors()

async def setup_browser(p, headless=True):
    """
    Launches the browser with persistent context and a standard User-Agent.
    """
    context = await p.chromium.launch_persistent_context(
        user_data_dir=USER_DATA_DIR,
        headless=headless,
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        args=["--no-sandbox", "--disable-setuid-sandbox"]
    )
    context.set_default_navigation_timeout(90000)
    page = await context.new_page()
    return context, page

async def inject_start_button(page):
    """
    Injects a floating 'Start Bot' button into the WhatsApp Web interface.
    """
    await page.evaluate("""() => {
        if (document.getElementById('antigravity-start-button')) return;

        const btn = document.createElement('button');
        btn.id = 'antigravity-start-button';
        btn.innerHTML = '🚀 Finalize Login & Start Menu';
        btn.style.position = 'fixed';
        btn.style.bottom = '30px';
        btn.style.right = '30px';
        btn.style.zIndex = '999999';
        btn.style.padding = '18px 30px';
        btn.style.backgroundColor = '#25D366';
        btn.style.color = 'white';
        btn.style.border = 'none';
        btn.style.borderRadius = '50px';
        btn.style.cursor = 'pointer';
        btn.style.fontSize = '18px';
        btn.style.fontWeight = 'bold';
        btn.style.boxShadow = '0 6px 20px rgba(0,0,0,0.4)';
        btn.style.transition = 'all 0.3s ease';

        btn.onmouseover = () => {
            btn.style.backgroundColor = '#128C7E';
            btn.style.transform = 'translateY(-2px)';
        };
        btn.onmouseout = () => {
            btn.style.backgroundColor = '#25D366';
            btn.style.transform = 'translateY(0)';
        };
        btn.onclick = () => {
            btn.style.opacity = '0.7';
            btn.innerHTML = '⌛ Validating Login...';
            window.startBotSignal();
        };

        document.body.appendChild(btn);
    }""")

async def validate_login(page):
    """
    Checks if the user is actually logged in by waiting for the chat list.
    We wait up to 15 seconds to handle slower background loads.
    """
    try:
        # Wait for the side pane (where chats are listed)
        pane = await page.wait_for_selector(SELECTORS.get('chat_list_pane', "//div[@id='pane-side']"), timeout=15000)
        return pane is not None
    except:
        return False

async def monitor_messages_loop(page):
    """
    Real-time monitoring of incoming messages.
    """
    print("\n--- Monitoring Incoming Messages (Real-Time) ---")
    print("Press Ctrl+C to return to menu.\n")
    
    last_seen_messages = set()
    while True:
        try:
            chats = await page.query_selector_all("//div[@role='listitem']")
            for chat in chats:
                unread_badge = await chat.query_selector("//span[@aria-label='Unread message' or contains(@aria-label, 'unread')]")
                if unread_badge:
                    sender_elem = await chat.query_selector("//span[@title and @dir='auto']")
                    if sender_elem:
                        sender_name = await sender_elem.get_attribute("title")
                        msg_snippet_elem = await chat.query_selector("//span[contains(@class, 'selectable-text')]")
                        msg_text = await msg_snippet_elem.inner_text() if msg_snippet_elem else "Media/System Message"
                        
                        msg_id = f"{sender_name}:{msg_text}"
                        if msg_id not in last_seen_messages:
                            print(f"[{time.strftime('%H:%M:%S')}] {sender_name}: {msg_text}")
                            last_seen_messages.add(msg_id)
                            if len(last_seen_messages) > 100: last_seen_messages.clear()
        except asyncio.CancelledError:
            break
        except:
            pass
        await asyncio.sleep(2)

async def send_whatsapp_message(page, target_name, message, count=1):
    """
    Automates searching for a contact or opening a direct chat via phone number.
    Supports sending the message multiple times (count).
    """
    import re
    # Check if target_name is a phone number (digits and opt. +)
    is_phone = re.match(r'^\+?[0-9\s\-]{7,20}$', target_name.strip())
    
    try:
        if is_phone:
            # Direct navigation for phone numbers (saved or unsaved)
            phone = re.sub(r'[^0-9]', '', target_name)
            print(f"\n[Opening direct chat for phone: {phone}...]")
            await page.goto(f"https://web.whatsapp.com/send?phone={phone}")
            
            # Wait for message box to appear (this indicates chat loaded)
            msg_box_selector = SELECTORS.get('message_box', "xpath=//div[@contenteditable='true'][@data-tab='10']")
            try:
                msg_box = await page.wait_for_selector(msg_box_selector, timeout=30000)
            except:
                print(f"❌ Error: Chat for {target_name} could not be loaded (ensure number is correct and has country code).")
                return False
        else:
            # Existing search logic for names
            print(f"\n[Searching for name: '{target_name}'...]")
            # 1. Click on the search bar
            search_box_selector = SELECTORS.get('search_box', "xpath=//div[@contenteditable='true'][@data-tab='3']")
            search_box = await page.wait_for_selector(search_box_selector, timeout=10000)
            await search_box.click()
            
            # Clear search box
            await page.keyboard.down("Control")
            await page.keyboard.press("a")
            await page.keyboard.up("Control")
            await page.keyboard.press("Backspace")
            
            await search_box.type(target_name)
            
            # 2. Wait for search results
            print("[Waiting for search results...]")
            await asyncio.sleep(4)
            
            # 3. Find and verify matches
            found_matches = []
            seen_titles = set()
            
            title_selectors = [
                SELECTORS.get('chat_titles', "xpath=//div[@role='listitem']//span[@title]"),
                SELECTORS.get('chat_list_pane', "xpath=//div[@id='pane-side']") + "//span[@title]",
                "xpath=//span[@title and @dir='auto']"
            ]
            
            for selector in title_selectors:
                elements = await page.query_selector_all(selector)
                for el in elements:
                    title = await el.get_attribute("title")
                    if title and title not in seen_titles:
                        seen_titles.add(title)
                        if target_name.lower() in title.lower():
                            found_matches.append((title, el))

            match_elem = None
            if not found_matches:
                print(f"❌ Error: No contacts found matching '{target_name}'.")
                return False
            
            exact_match = next((m for m in found_matches if m[0].strip().lower() == target_name.strip().lower()), None)
            
            if exact_match:
                target_name, match_elem = exact_match
                print(f"✅ Exact match found: {target_name}")
            elif len(found_matches) == 1:
                target_name, match_elem = found_matches[0]
                print(f"✅ Single match found: {target_name}")
            else:
                print(f"\nMultiple contacts found for '{target_name}':")
                for i, (title, _) in enumerate(found_matches, 1):
                    print(f"{i}. {title}")
                print(f"{len(found_matches) + 1}. None of these (Cancel)")
                
                try:
                    choice = input(f"\nSelect a person (1-{len(found_matches) + 1}): ")
                    idx = int(choice) - 1
                    if 0 <= idx < len(found_matches):
                        target_name, match_elem = found_matches[idx]
                    else:
                        print("❌ Operation cancelled by user.")
                        return False
                except ValueError:
                    print("❌ Invalid input. Operation cancelled.")
                    return False

            if match_elem:
                await match_elem.click()
                await asyncio.sleep(2) # Wait for chat to open and load
            else:
                return False

        # --- typing and sending logic loop ---
        msg_box_selector = SELECTORS.get('message_box', "xpath=//div[@contenteditable='true'][@data-tab='10']")
        msg_box = await page.wait_for_selector(msg_box_selector, timeout=10000)
        
        for i in range(1, count + 1):
            status = f" ({i}/{count})" if count > 1 else ""
            print(f"🚀 Sending message{status} to {target_name}...")
            await msg_box.click()
            # Simulate human typing speed
            await msg_box.type(message, delay=random.randint(50, 150))
            await page.keyboard.press("Enter")
            
            if i < count:
                # Randomized safety delay between repeats
                wait_time = random.randint(5, 12)
                print(f"🕒 Anti-Ban: Waiting {wait_time}s before next send...")
                await asyncio.sleep(wait_time)
            else:
                # Final wait for the last message
                await asyncio.sleep(3) 
        
        print(f"✅ Successfully finished sending to {target_name}!")
        return True

    except Exception as e:
        print(f"❌ An error occurred during automation: {str(e)}")
        return False

async def handle_menu():
    """
    The main Terminal Menu Loop.
    """
    tags = load_tags()
    while True:
        print("\n" + "="*30)
        print("   WHATSAPP BOT - MAIN MENU")
        print("="*30)
        print("1. Send Message (Visible Browser)")
        print("2. Send Message (Headless/Background)")
        print("3. Bulk Message (Multiple Names/Numbers)")
        print("4. Manage Tags & Broadcast")
        print("5. Re-Login / Scan QR Code")
        print("6. Exit")
        choice = input("\nSelect an option (1-6): ")

        if choice in ['1', '2']:
            target = input("Enter name or phone number (+country code): ")
            message = input("Enter your message: ")
            is_headless = (choice == '2')
            async with async_playwright() as p:
                context, page = await setup_browser(p, headless=is_headless)
                await page.goto("https://web.whatsapp.com")
                if await validate_login(page):
                    await send_whatsapp_message(page, target, message)
                await context.close()

        elif choice == '3':
            print("\n" + "—"*40)
            print("   BULK SENDING (MESSAGE REPEATER)")
            print("—"*40)
            target = input("Enter name or phone number (+country code): ")
            message = input("Enter your message: ")
            try:
                count = int(input("How many times to send? (e.g. 5): "))
            except ValueError:
                print("❌ Invalid count. Please enter a number.")
                continue
            
            async with async_playwright() as p:
                context, page = await setup_browser(p, headless=True)
                await page.goto("https://web.whatsapp.com")
                if await validate_login(page):
                    await send_whatsapp_message(page, target, message, count=count)
                await context.close()

        elif choice == '4':
            print("\n--- Manage Tags & Broadcast ---")
            print("1. Create/Update Tag")
            print("2. Send Broadcast")
            sub_choice = input("Select an option: ")
            if sub_choice == '1':
                tag_name = input("Enter tag name (e.g. Family): ")
                names = input("Enter names separated by comma: ").split(',')
                tags[tag_name.strip()] = [n.strip() for n in names]
                save_tags(tags)
                print(f"✅ Tag '{tag_name}' saved.")
            elif sub_choice == '2':
                tag_name = input("Enter tag name to broadcast to: ")
                if tag_name in tags:
                    message = input("Enter broadcast message: ")
                    async with async_playwright() as p:
                        context, page = await setup_browser(p, headless=True)
                        await page.goto("https://web.whatsapp.com")
                        if await validate_login(page):
                            targets = tags[tag_name]
                            for i, name in enumerate(targets, 1):
                                print(f"\n--- Progress: {i}/{len(targets)} ---")
                                print(f"[Broadcasting to {name}...]")
                                await send_whatsapp_message(page, name, message)
                                
                                if i < len(targets):
                                    wait_time = random.randint(15, 30)
                                    print(f"🕒 Anti-Ban: Sleeping for {wait_time} seconds before next message...")
                                    await asyncio.sleep(wait_time)
                        await context.close()
                else:
                    print("❌ Tag not found.")

        elif choice == '5':
            await initial_login_flow()

        elif choice == '6':
            print("Exiting Bot. Goodbye!")
            sys.exit()

async def initial_login_flow():
    """
    Initial headful flow to scan QR code and save session.
    """
    async with async_playwright() as p:
        context, page = await setup_browser(p, headless=False)
        # Setup the signal bridge
        bot_start_event = asyncio.Event()
        
        # Add closure detection: if browser closes, trigger the event to break the wait
        context.on("close", lambda: bot_start_event.set())
        await page.expose_binding("startBotSignal", lambda source: bot_start_event.set())

        print("\n[Opening WhatsApp Web in Browser...]")
        await page.goto("https://web.whatsapp.com", wait_until="domcontentloaded")
        
        print("\n--- ACTION REQUIRED ---")
        print("1. Scan QR code if needed.")
        print("2. Once your chats appear, click the green button in your browser.")
        print("(Or close the browser window to return to the menu)")
        
        await inject_start_button(page)

        # Loop until valid login or user closes
        while True:
            await bot_start_event.wait()
            
            # Use try-except to check if page/context is still valid
            try:
                is_closed = page.is_closed()
            except:
                is_closed = True

            if is_closed:
                print("\n[Browser closed by user. Returning to menu...]")
                break

            bot_start_event.clear() # Reset for next attempt if needed

            if await validate_login(page):
                print("✅ Login verified! Saving session state...")
                await context.storage_state(path=STATE_FILE)
                print(f"✅ Session saved permanently to '{STATE_FILE}'.")
                break
            else:
                print("\n⚠️  Warning: Login not detected! Please ensure you scan the QR and see your chats before clicking.")
                try:
                    await page.evaluate("alert('Login not detected! Please scan the QR code and wait for your chats to load before clicking.')")
                    await page.evaluate("document.getElementById('antigravity-start-button').innerHTML = '🚀 Finalize Login & Start Menu'")
                    await page.evaluate("document.getElementById('antigravity-start-button').style.opacity = '1'")
                except:
                    pass # Browser might have closed right at this moment

        try:
            if not page.is_closed():
                await context.close()
                print("\n[Initial Login Complete. Entering Menu...]")
        except:
            pass # Already closed

async def main():
    # Fix for Windows asyncio loop cleanup issues
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    # Check if session already exists
    if not os.path.exists(USER_DATA_DIR):
        print("No existing session found. Starting initial login...")
        await initial_login_flow()
    
    await handle_menu()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped.")
    except SystemExit:
        pass
