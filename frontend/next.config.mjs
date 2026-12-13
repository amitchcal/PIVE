const backend=process.env.API_INTERNAL_URL || 'http://127.0.0.1:8000';
export default {
  poweredByHeader:false,
  async rewrites(){if(process.env.VERCEL==='1')return [];return [{source:'/api/:path*',destination:`${backend}/api/:path*`}];},
  async headers(){return [{source:'/:path*',headers:[{key:'X-Content-Type-Options',value:'nosniff'},{key:'X-Frame-Options',value:'DENY'},{key:'Referrer-Policy',value:'no-referrer'}]}];}
};
