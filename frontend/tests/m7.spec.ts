import {test,expect} from '@playwright/test';
test('M7 HTTPS cookie, secure access and disabled integration checks',async({page})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await page.goto('/');expect(page.url()).toMatch(/^https:\/\/localhost:3443/);
 const invalid=await page.request.post('/api/v1/auth/session',{data:{email:'qa-owner@example.test',password:'fictional-browser-test-password'},headers:{Origin:'https://wrong.example.test'}});expect(invalid.status()).toBe(403);
 await page.getByLabel('Email',{exact:true}).fill('qa-owner@example.test');await page.getByLabel('Password',{exact:true}).fill('fictional-browser-test-password');await page.getByRole('button',{name:'Open workspace'}).click();await expect(page.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();
 const cookies=await page.context().cookies();const session=cookies.find(c=>c.name==='pive_session')!;expect(session.secure).toBeTruthy();expect(session.httpOnly).toBeTruthy();expect(session.sameSite).toBe('Lax');
 const bad=await page.request.post('/api/v1/scores/recalculate',{data:{},headers:{Origin:'https://localhost:3443','X-CSRF-Token':'wrong','Idempotency-Key':'fixture-m7-wrong'}});expect(bad.status()).toBe(403);
 const status=await (await page.request.get('/api/v1/payments/status')).json();expect(status.configured).toBeFalsy();expect(status.outbound_api_enabled).toBeFalsy();expect(status.live_enabled).toBeFalsy();
 await page.getByRole('button',{name:'Analytics',exact:false}).first().click();await page.getByLabel('Active idea',{exact:true}).selectOption({index:1});await expect(page.getByRole('heading',{name:'Payment validation · test mode'})).toBeVisible();await expect(page.getByText(/Test callback disabled: local test-account setup is required/)).toBeVisible();
 await page.screenshot({path:'../work/m7-staging-desktop.png',fullPage:true});await page.setViewportSize({width:390,height:844});await expect(page.locator('body')).toHaveJSProperty('scrollWidth',390);await page.screenshot({path:'../work/m7-staging-mobile.png',fullPage:true});
 await page.getByRole('button',{name:'Log out',exact:true}).click();await expect(page.getByRole('button',{name:'Open workspace'})).toBeVisible();expect((await page.request.get('/api/v1/payments/connections')).status()).toBe(401);expect(errors).toEqual([]);
});
