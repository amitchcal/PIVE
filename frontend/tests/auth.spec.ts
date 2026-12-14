import {test,expect,Page,APIRequestContext} from '@playwright/test';
import {randomUUID} from 'node:crypto';

const base=process.env.PIVE_TEST_URL||'http://localhost:3100';
const password='QaPass1!';
const unique=()=>`qa-auth-${Date.now()}-${randomUUID().slice(0,8)}@example.test`;
async function inbox(request:APIRequestContext,email:string,subject:string){
 let link='';
 await expect.poll(async()=>{
  const response=await request.get('http://127.0.0.1:8025/messages');
  const rows=await response.json();const message=rows.filter((r:any)=>r.to===email&&r.subject===subject).at(-1);
  link=message?.body.match(/http:\/\/localhost:\d+\/#auth=[^\s]+/)?.[0]||'';return Boolean(link);
 },{timeout:10000}).toBeTruthy();
 return link;
}
async function signIn(page:Page,email:string,value=password){
 await page.goto('/');await page.getByLabel('Email',{exact:true}).fill(email);await page.getByLabel('Password',{exact:true}).fill(value);await page.getByRole('button',{name:'Open workspace'}).click();
}
async function register(page:Page,request:APIRequestContext,email:string,value=password){
 await page.goto('/');await page.getByRole('button',{name:'New user? Sign up',exact:true}).click();
 await page.getByLabel('Email',{exact:true}).fill(email);await page.getByLabel('Password',{exact:true}).fill(value);await page.getByLabel('Confirm password',{exact:true}).fill(value);await page.getByRole('button',{name:'Create account',exact:true}).click();
 await expect(page.getByRole('status')).toContainText('verification link');
 return inbox(request,email,'Verify your PIVE email');
}
async function activate(page:Page,link:string){
 await page.goto(link);await expect(page.getByRole('heading',{name:'Verify your email',exact:true})).toBeVisible();await expect(page).toHaveURL(base+'/');
 await page.getByRole('button',{name:'Verify email',exact:true}).click();await expect(page.getByRole('status')).toContainText('Email verified');
}

test('AUTH password policy, confirmation, invalid links and mobile layout',async({page})=>{
 await page.setViewportSize({width:390,height:844});await page.goto('/');await page.getByRole('button',{name:'New user? Sign up',exact:true}).click();await page.getByLabel('Email',{exact:true}).fill(unique());
 for(const value of ['QaPas1!','qapass1!','QAPASS1!','QaPass!!','QaPass11']){
  await page.getByLabel('Password',{exact:true}).fill(value);await page.getByLabel('Confirm password',{exact:true}).fill(value);await page.getByRole('button',{name:'Create account',exact:true}).click();await expect(page.locator('[role=alert].error')).toContainText(/password|uppercase|lowercase|number|special|characters/i);
 }
 await page.getByLabel('Password',{exact:true}).fill(password);await page.getByLabel('Confirm password',{exact:true}).fill('OtherPw2!');await page.getByRole('button',{name:'Create account',exact:true}).click();await expect(page.locator('[role=alert].error')).toContainText('Passwords do not match');
 await page.getByRole('button',{name:'Show password',exact:true}).click();await expect(page.getByLabel('Password',{exact:true})).toHaveAttribute('type','text');await page.getByRole('button',{name:'Hide password',exact:true}).click();
 await expect(page.locator('body')).toHaveJSProperty('scrollWidth',390);
 await page.goto('/#auth=reset&token='+'x'.repeat(43));await page.getByLabel('New password',{exact:true}).fill(password);await page.getByLabel('Confirm password',{exact:true}).fill(password);await page.getByRole('button',{name:'Reset password',exact:true}).click();await expect(page.locator('[role=alert].error')).toContainText('invalid or expired');await expect(page).toHaveURL(base+'/');
 await page.screenshot({path:'../work/auth-mobile-invalid-link.png',fullPage:true});
});

test('AUTH verified signup trims boundary spaces and isolates another user',async({page,request,browser})=>{
 const email=unique();const link=await register(page,request,email,'  '+password+'  ');
 await page.getByRole('button',{name:'Back to sign in',exact:true}).click();await page.getByLabel('Email',{exact:true}).fill(email);await page.getByLabel('Password',{exact:true}).fill(password);await page.getByRole('button',{name:'Open workspace'}).click();await expect(page.locator('[role=alert].error')).toContainText('Invalid email or password');
 await activate(page,link);await page.goto(link);await page.getByRole('button',{name:'Verify email',exact:true}).click();await expect(page.locator('[role=alert].error')).toContainText(/invalid|already used/);
 await signIn(page,email);await expect(page.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();const own=await (await page.request.get('/api/v1/portfolio')).json();expect(own.items).toEqual([]);
 await page.getByRole('button',{name:'New idea',exact:false}).click();for(const [label,value] of Object.entries({'Name':'FICTIONAL private auth offer '+email,'Original Text':'Fictional signup privacy test','Audience':'Electrical Engineers','Problem':'Fictional repeat work','Outcome':'Fictional time saving','Description':'Fictional template','Delivery Model':'Download','Channel':'Manual outreach'}))await page.getByLabel(label,{exact:true}).fill(value);await page.getByRole('button',{name:'Create idea & offer'}).click();await expect(page.getByRole('heading',{name:'Evidence',exact:true})).toBeVisible();
 const rows=await (await page.request.get('/api/v1/portfolio')).json();expect(rows.items).toHaveLength(1);const idea=rows.items[0];
 const other=await browser.newContext({baseURL:base});const legacy=await other.newPage();await signIn(legacy,'qa-owner@example.test','fictional-browser-test-password');await expect(legacy.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();const legacyRows=await (await legacy.request.get('/api/v1/portfolio')).json();expect(legacyRows.items.every((r:any)=>r.id!==idea.id)).toBeTruthy();
 expect((await legacy.request.get('/api/v1/ideas/'+idea.id)).status()).toBe(404);expect((await legacy.request.get('/api/v1/offers/'+idea.offer.id)).status()).toBe(404);
 const legacyOffer=legacyRows.items[0].offer.id;expect((await page.request.get('/api/v1/offers/'+legacyOffer)).status()).toBe(404);
 const bad=await page.request.post('/api/v1/auth/signup',{data:{email:unique(),password},headers:{Origin:'https://wrong.example.test'}});expect(bad.status()).toBe(403);
 await other.close();await page.getByRole('button',{name:'Log out',exact:true}).click();const before=(await (await request.get('http://127.0.0.1:8025/messages')).json()).length;
 await register(page,request,email);const after=(await (await request.get('http://127.0.0.1:8025/messages')).json()).length;expect(after).toBe(before);
});

test('AUTH change password checks current secret and revokes every session',async({page,request,browser})=>{
 const email=unique();await activate(page,await register(page,request,email));await signIn(page,email);await expect(page.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();
 const second=await browser.newContext({baseURL:base});const another=await second.newPage();await signIn(another,email);await expect(another.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Settings',exact:false}).first().click();await page.getByLabel('Current password',{exact:true}).fill('wrong');await page.getByLabel('New password',{exact:true}).fill('NewPass2!');await page.getByLabel('Confirm new password',{exact:true}).fill('NewPass2!');await page.getByRole('button',{name:'Change password',exact:true}).click();await expect(page.locator('[role=alert].error')).toContainText('Current password is incorrect');
 await page.getByLabel('Current password',{exact:true}).fill('  '+password+'  ');await page.getByRole('button',{name:'Change password',exact:true}).click();await expect(page.getByRole('heading',{name:'Welcome back',exact:true})).toBeVisible();expect((await another.request.get('/api/v1/auth/session')).status()).toBe(401);
 await signIn(page,email,password);await expect(page.locator('[role=alert].error')).toContainText('Invalid email or password');await signIn(page,email,'NewPass2!');await expect(page.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();await second.close();
});

test('AUTH forgot and reset password use generic acknowledgement and one-use links',async({page,request,browser})=>{
 const email=unique();await activate(page,await register(page,request,email));await signIn(page,email);await expect(page.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();
 const session=await browser.newContext({baseURL:base});const oldSession=await session.newPage();await signIn(oldSession,email);await expect(oldSession.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();await page.getByRole('button',{name:'Log out',exact:true}).click();
 await page.getByRole('button',{name:'Forgot password?',exact:true}).click();await page.getByLabel('Email',{exact:true}).fill(unique());await page.getByRole('button',{name:'Send reset link',exact:true}).click();await expect(page.getByRole('status')).toHaveText('If an active account matches this email, a password reset link has been sent.');
 await page.getByLabel('Email',{exact:true}).fill(email);await page.getByRole('button',{name:'Send reset link',exact:true}).click();await expect(page.getByRole('status')).toHaveText('If an active account matches this email, a password reset link has been sent.');const link=await inbox(request,email,'Reset your PIVE password');await oldSession.goto(link);await expect(oldSession.getByRole('heading',{name:'Reset your password',exact:true})).toBeVisible();await expect(oldSession).toHaveURL(base+'/');
 await page.goto(link);await expect(page).toHaveURL(base+'/');await page.getByLabel('New password',{exact:true}).fill('  ResetPw3!  ');await page.getByLabel('Confirm password',{exact:true}).fill('ResetPw3!');await page.getByRole('button',{name:'Reset password',exact:true}).click();await expect(page.getByRole('status')).toContainText('Password reset');expect((await oldSession.request.get('/api/v1/auth/session')).status()).toBe(401);
 await page.goto(link);await page.getByLabel('New password',{exact:true}).fill('OtherPw4!');await page.getByLabel('Confirm password',{exact:true}).fill('OtherPw4!');await page.getByRole('button',{name:'Reset password',exact:true}).click();await expect(page.locator('[role=alert].error')).toContainText('invalid or expired');
 await signIn(page,email,password);await expect(page.locator('[role=alert].error')).toContainText('Invalid email or password');await signIn(page,email,'ResetPw3!');await expect(page.getByRole('heading',{name:'Portfolio',exact:true})).toBeVisible();await session.close();
});
