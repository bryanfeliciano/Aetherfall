"""Optional end-to-end browser test; requires Playwright and installed Chromium."""
import os, sys, tempfile, subprocess, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,AETHER_DB=tmp+'/test.db')
    subprocess.run([sys.executable,'-c',"""import server as s
p=s.new_player({'cls':'Warrior','ancestry':'Human'},'browser-test')
p['items']=[s.item('Warrior',kind='Axe')]
p['potions']=3;p['greater_potions']=1
s.persist('browser-test',p);s.db.commit()"""],cwd=root,env=env,check=True)
    proc=subprocess.Popen([sys.executable,'server.py','--port','18082'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try: urllib.request.urlopen('http://127.0.0.1:18082',timeout=.2).close();break
            except OSError:time.sleep(.05)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('AETHER_CHROMIUM') or None,headless=True)
            page=browser.new_page(viewport={'width':1280,'height':720})
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.add_init_script("""localStorage.aetherToken='browser-test';
                window.mockPad={index:0,connected:true,mapping:'standard',id:'Simulated Xbox controller',axes:[0,0,0,0],buttons:Array.from({length:17},()=>({pressed:false,value:0}))};
                Object.defineProperty(navigator,'getGamepads',{value:()=>[window.mockPad]});
            """)
            page.goto('http://127.0.0.1:18082')
            page.locator('#enter').click()
            expect(page.locator('#game')).to_be_visible()
            page.wait_for_function("state && state.me && state.me.favorites.length===2")
            page.locator('#playFullscreen').click()
            page.wait_for_function("document.fullscreenElement?.id==='game'")
            page.keyboard.down('c')
            page.wait_for_function("state.me.guard")
            assert page.evaluate("document.fullscreenElement?.id==='game'")
            page.keyboard.up('c')
            page.wait_for_function("!state.me.guard")
            page.keyboard.press('g')
            page.wait_for_function("state.me.station==='bank'")
            expect(page.locator('#stationTitle')).to_have_text('Account bank')
            expect(page.locator('[data-service=bank]')).to_be_visible()
            expect(page.locator('[data-service=alchemy]')).to_be_hidden()
            page.locator('#panelClose').click()
            page.wait_for_function("state.me.station===null")
            assert page.evaluate("document.querySelector('#view').getBoundingClientRect().width")>=1200
            page.locator('#playInventory').click()
            expect(page.locator('#quickMenu')).to_be_visible()
            axe=page.locator('.quickRow').filter(has_text='Iron Axe')
            axe.locator('.star').click()
            page.wait_for_function("state.me.favorites.includes(state.me.items[0].id)")
            page.locator('[data-quick-tab=favorites]').click()
            expect(page.locator('#quickRows')).to_contain_text('Iron Axe')
            page.screenshot(path=str(Path(tmp)/'fullscreen-favorites.png'))
            page.locator('.quickRow').filter(has_text='Iron Axe').locator('.primary').click()
            page.wait_for_function("state.me.weapon.kind==='Axe'")
            expect(page.locator('#quickMenu')).to_be_hidden()
            def press(index):
                page.evaluate("(i)=>{mockPad.buttons[i]={pressed:true,value:1}}",index)
                page.wait_for_timeout(100)
                page.evaluate("(i)=>{mockPad.buttons[i]={pressed:false,value:0}}",index)
                page.wait_for_timeout(100)
            saved_primary=page.evaluate("state.me.weapon.id")
            press(3)
            page.wait_for_function("state.me.active_weapon_slot==='backup'")
            press(3)
            page.wait_for_function("state.me.weapon.id==="+repr(saved_primary))
            press(9)
            expect(page.locator('#quickTitle')).to_have_text('Expedition')
            press(0)
            page.wait_for_function("state.wave===1 && !state.safe")
            # Synthetic controller axes through the real client/server movement pipeline.
            old=page.evaluate("({x:state.me.x,y:state.me.y,a})")
            page.evaluate("mockPad.axes[1]=-1;mockPad.axes[2]=.75")
            page.wait_for_timeout(450)
            page.evaluate("mockPad.axes=[0,0,0,0]")
            pos=page.evaluate("({x:state.me.x,y:state.me.y,a})")
            assert abs(pos['a']-old['a'])>.1,(old,pos)
            assert abs(pos['x']-old['x'])+abs(pos['y']-old['y'])>.1,(old,pos)
            page.evaluate("mockPad.buttons[6]={pressed:true,value:1}")
            page.wait_for_function("state.me.guard")
            page.evaluate("mockPad.buttons[6]={pressed:false,value:0}")
            page.wait_for_function("!state.me.guard")
            before=page.evaluate("state.me.potions")
            press(13)
            page.wait_for_function(f"state.me.potions==={before-1}")
            press(2)
            expect(page.locator('#quickTitle')).to_have_text('Favorites')
            # D-pad down selects Greater potion (second default favorite); A consumes.
            press(13);press(0)
            page.wait_for_function("state.me.greater_potions===0")
            press(5)
            expect(page.locator('#quickTitle')).to_have_text('Inventory')
            press(5)
            expect(page.locator('.quickRow.active')).to_contain_text('Short Sword')
            press(15)
            expect(page.locator('#quickTitle')).to_have_text('Spells')
            press(5);press(0)
            page.wait_for_function("state.me.runes[0]==='Frost'")
            old_event=page.evaluate("state.me.event")
            page.evaluate("mockPad.buttons[7]={pressed:true,value:1}")
            page.wait_for_function(f"state.me.event>{old_event} && state.me.animation==='attack'")
            page.evaluate("mockPad.buttons[7]={pressed:false,value:0}")
            press(8)
            expect(page.locator('#quickTitle')).to_have_text('Controls')
            expect(page.locator('#quickHint')).to_contain_text('Simulated Xbox controller')
            press(1)
            expect(page.locator('#quickMenu')).to_be_hidden()
            page.screenshot(path=str(Path(tmp)/'fullscreen-gameplay.png'))
            assert not errors,errors
            browser.close()
            print('Chromium browser smoke test passed: fullscreen, favorites/weapon equip, gamepad menu, movement, look, guard, both potions, spell selection, attack and controls; no page errors.')
    finally:
        proc.terminate();proc.wait()
