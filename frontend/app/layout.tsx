import type { Metadata } from 'next';
import './globals.css';
export const metadata:Metadata={title:'PIVE | Evidence before investment',description:'Private manual-evidence product validation workspace'};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
