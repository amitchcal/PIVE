import {test,expect} from '@playwright/test';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

test('User manual renders every navigation target and remains usable on desktop and mobile',async({page})=>{
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.setViewportSize({width:1280,height:900});
 await page.goto(pathToFileURL(resolve('../docs/user-guide/user-manual.html')).href);
 await expect(page).toHaveTitle('PIVE user manual');
 const links=await page.locator('nav a').evaluateAll(elements=>elements.map(element=>element.getAttribute('href')||''));
 expect(links.length).toBeGreaterThanOrEqual(10);
 for(const href of links)expect(await page.locator('[id="'+href.slice(1)+'"]').count(),href).toBe(1);
 await expect(page.locator('body')).toHaveJSProperty('scrollWidth',1280);
 await page.screenshot({path:'../work/manual-desktop.png'});
 await page.getByRole('link',{name:'3. Idea brief',exact:true}).click();await expect(page.locator('[id="3-idea-brief"]')).toBeInViewport();
 await page.setViewportSize({width:390,height:844});await page.goto(pathToFileURL(resolve('../docs/user-guide/user-manual.html')).href);
 await expect(page.locator('body')).toHaveJSProperty('scrollWidth',390);
 await page.screenshot({path:'../work/manual-mobile.png'});
 await page.getByRole('link',{name:'1. Accounts',exact:true}).click();await expect(page.locator('[id="1-accounts"]')).toBeInViewport();
 expect(errors).toEqual([]);
});
