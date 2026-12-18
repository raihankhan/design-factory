import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import Experience from '../components/Experience';

export default function Page() {
  const base = process.env.PAGES_BASE_PATH || '';
  const html = readFileSync(join(process.cwd(), 'content.html'), 'utf8')
    .replaceAll('src="assets/', `src="${base}/assets/`)
    .replace('class="hero-copy"', 'class="hero-copy flex flex-col"')
    .replace('class="header-inner wrap"', 'class="header-inner wrap flex items-center justify-between"');
  return <Experience html={html} />;
}
