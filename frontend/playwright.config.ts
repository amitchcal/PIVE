import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./tests',workers:1,retries:0,timeout:60000,use:{ignoreHTTPSErrors:process.env.PIVE_TEST_LOCAL_TLS==='true',baseURL:process.env.PIVE_TEST_URL||'http://localhost:3000',trace:'retain-on-failure'},reporter:[['list'],['json',{outputFile:'test-results/results.json'}]]});
