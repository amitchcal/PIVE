'use client';
import {FormEvent,useEffect,useState} from 'react';
type Api=(path:string,body?:unknown,method?:string)=>Promise<any>;
const help='8–256 characters, including an uppercase letter, a lowercase letter, a number and a special character. Leading and trailing spaces are removed.';
export function PasswordField({label,name,policy=false}:{label:string;name:string;policy?:boolean}){
 const [shown,setShown]=useState(false);
 return <label>{label}<input aria-label={label} name={name} type={shown?'text':'password'} required maxLength={1024} autoComplete={name==='current_password'||name==='password'&&!policy?'current-password':'new-password'}/><button type="button" className="text-button" aria-label={`${shown?'Hide':'Show'} ${label.toLowerCase()}`} onClick={()=>setShown(!shown)}>{shown?'Hide':'Show'}</button>{policy&&<small className="help">{help}</small>}</label>
}
export default function AuthScreen({api,onLogin,initialNotice=''}:{api:Api;onLogin:(email:string)=>Promise<void>;initialNotice?:string}){
 const [mode,setMode]=useState('login');const [token,setToken]=useState('');const [busy,setBusy]=useState(false);const [error,setError]=useState('');const [notice,setNotice]=useState(initialNotice);
 useEffect(()=>{function readLink(){const params=new URLSearchParams(location.hash.slice(1));const flow=params.get('auth');if(flow==='verify'||flow==='reset'){setMode(flow);setToken(params.get('token')||'');setError('');setNotice('');history.replaceState(null,'',location.pathname+location.search)}}readLink();window.addEventListener('hashchange',readLink);return()=>window.removeEventListener('hashchange',readLink)},[]);
 function switchMode(next:string){setMode(next);setError('');setNotice('');setToken('')}
 async function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault();const form=new FormData(e.currentTarget);setBusy(true);setError('');setNotice('');
  try{
   const email=String(form.get('email')||'').trim().toLowerCase();const password=String(form.get('password')||'');
   if(['signup','reset'].includes(mode)&&password.trim()!==String(form.get('confirm_password')||'').trim())throw new Error('Passwords do not match');
   if(mode==='login'){const u=await api('/auth/session',{email,password},'POST');await onLogin(u.email)}
   else {
    const path={signup:'/auth/signup',forgot:'/auth/forgot-password',verify:'/auth/verify-email',reset:'/auth/reset-password'}[mode as 'signup'|'forgot'|'verify'|'reset'];
    const body=mode==='signup'?{email,password}:mode==='forgot'?{email}:mode==='verify'?{token}:{token,new_password:password};
    const result=await api(path,body,'POST');setNotice(result.message);if(mode==='verify'||mode==='reset'){setMode('login');setToken('')}
   }
  }catch(e){setError(e instanceof Error?e.message:'Request failed')}finally{setBusy(false)}
 }
 const title=({login:'Welcome back',signup:'Create your account',forgot:'Forgot password',verify:'Verify your email',reset:'Reset your password'} as Record<string,string>)[mode];
 return <main className="login"><section className="login-story"><div className="wordmark">PIVE <span>PRODUCT INTELLIGENCE</span></div><p className="eyebrow">EVIDENCE BEFORE INVESTMENT</p><h1>Turn ideas into<br/>informed decisions.</h1><p>A private workspace to define offers, review evidence and validate commercial potential.</p></section><section className="login-form"><div><p className="eyebrow">YOUR WORKSPACE</p><h1>{title}</h1><p>{mode==='login'?'Sign in to your private workspace.':mode==='signup'?'Verify your email to activate your own private workspace.':mode==='forgot'?'Enter your account email to receive a reset link.':mode==='verify'?'Confirm to activate the account requested for this email.':'Choose a new password. All existing sessions will be signed out.'}</p>
 <form key={mode} onSubmit={submit}>
 {['login','signup','forgot'].includes(mode)&&<label>Email<input name="email" type="email" required maxLength={254} autoComplete="email"/></label>}
 {['login','signup','reset'].includes(mode)&&<PasswordField label={mode==='reset'?'New password':'Password'} name="password" policy={mode!=='login'}/>}
 {['signup','reset'].includes(mode)&&<PasswordField label="Confirm password" name="confirm_password"/>}
 <button disabled={busy||(['verify','reset'].includes(mode)&&!token)}>{busy?'Please wait…':({login:'Open workspace →',signup:'Create account',forgot:'Send reset link',verify:'Verify email',reset:'Reset password'} as Record<string,string>)[mode]}</button></form>
 {error&&<div role="alert" className="error">{error}</div>}{notice&&<div role="status" className="notice">{notice}</div>}
 <div className="form-actions">{mode!=='login'&&<button className="text-button" onClick={()=>switchMode('login')}>Back to sign in</button>}{mode==='login'&&<><button className="text-button" onClick={()=>switchMode('signup')}>New user? Sign up</button><button className="text-button" onClick={()=>switchMode('forgot')}>Forgot password?</button></>}</div>
 <p className="help">Verification links expire in 30 minutes; reset links expire in 15 minutes. Application data is retained for up to 90 days.</p></div></section></main>
}

export function ChangePassword({api,onChanged}:{api:Api;onChanged:(message:string)=>void}){
 const [busy,setBusy]=useState(false);const [error,setError]=useState('');
 async function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();const f=new FormData(e.currentTarget);setBusy(true);setError('');try{const password=String(f.get('new_password')||'');if(password.trim()!==String(f.get('confirm_password')||'').trim())throw new Error('Passwords do not match');const result=await api('/auth/change-password',{current_password:f.get('current_password'),new_password:password},'POST');onChanged(result.message)}catch(e){setError(e instanceof Error?e.message:'Request failed')}finally{setBusy(false)}}
 return <section className="panel"><h2>Change password</h2><form onSubmit={submit}><PasswordField label="Current password" name="current_password"/><PasswordField label="New password" name="new_password" policy/><PasswordField label="Confirm new password" name="confirm_password"/><button disabled={busy}>Change password</button></form>{error&&<div role="alert" className="error">{error}</div>}</section>
}
