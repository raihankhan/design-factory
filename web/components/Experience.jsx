'use client';

import { useEffect } from 'react';

export default function Experience({html}) {
  useEffect(() => {
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const journey = document.querySelector('.hero-journey');
    const sections = [...document.querySelectorAll('.workflow, .team, .install')];
    const steps = [...document.querySelectorAll('.flow-step')];
    const nodes = [...document.querySelectorAll('.diagram-node')];
    let raf = 0;
    function render() {
      raf = 0;
      const progress = Math.max(0, Math.min(1, -journey.getBoundingClientRect().top / Math.max(1, journey.offsetHeight - journey.querySelector('.hero').offsetHeight)));
      const ease = progress * progress * (3 - 2 * progress);
      document.documentElement.classList.toggle('section-zoom', !motion.matches);
      journey.style.setProperty('--background-scale', motion.matches ? 1 : 1.55 - .55 * ease);
      journey.style.setProperty('--background-blur', motion.matches ? '2px' : (5 - 3 * ease) + 'px');
      sections.forEach(section => {
        const p = Math.max(0, Math.min(1, (window.innerHeight * .95 - section.getBoundingClientRect().top) / (window.innerHeight * .55)));
        const e = p * p * (3 - 2*p);
        section.style.setProperty('--section-scale', .82 + .18*e);
        section.style.setProperty('--section-opacity', .55 + .45*e);
      });
      let active = 0;
      steps.forEach((step, i) => { if (step.getBoundingClientRect().top <= window.innerHeight * .48) active = i; });
      nodes.forEach((node, i) => node.classList.toggle('active', i === active));
    }
    function schedule() { if (!raf) raf = requestAnimationFrame(render); }
    const tabs = [...document.querySelectorAll('[role="tab"]')];
    const commands = {
      claude: ['claude plugin marketplace add raihankhan/design-factory','claude plugin install design-factory@design-factory'],
      codex: ['codex plugin marketplace add raihankhan/design-factory','codex plugin add design-factory@design-factory'],
      puku: ['puku-cli plugin marketplace add raihankhan/design-factory','puku-cli plugin install design-factory@design-factory']
    };
    function select(tab) {
      tabs.forEach(t => { t.setAttribute('aria-selected', String(t === tab)); t.tabIndex = t === tab ? 0 : -1; });
      document.querySelector('#command-panel').setAttribute('aria-labelledby', tab.id);
      document.querySelector('#plugin-command').textContent = commands[tab.dataset.runtime].join('\n');
    }
    function click(event) {
      const tab = event.target.closest('[role="tab"]');
      if (tab) select(tab);
      const button = event.target.closest('[data-copy]');
      if (button) {
        const text = document.getElementById(button.dataset.copy).innerText;
        const status = document.querySelector('#copy-status');
        if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => { status.textContent = 'Command copied.'; button.classList.add('copied'); setTimeout(() => button.classList.remove('copied'), 1800); }).catch(() => { status.textContent = 'Copy failed. Select the command to copy it.'; });
        else status.textContent = 'Select the command to copy it.';
      }
    }
    function keydown(event) {
      const index = tabs.indexOf(event.target);
      if (index < 0) return;
      const next = event.key === 'ArrowRight' ? (index+1)%tabs.length : event.key === 'ArrowLeft' ? (index+tabs.length-1)%tabs.length : event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length-1 : -1;
      if (next >= 0) { event.preventDefault(); select(tabs[next]); tabs[next].focus(); }
    }
    window.addEventListener('scroll', schedule, {passive:true});
    window.addEventListener('resize', schedule);
    motion.addEventListener('change', schedule);
    document.addEventListener('click', click);
    document.addEventListener('keydown', keydown);
    schedule();
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('scroll', schedule); window.removeEventListener('resize', schedule);
      motion.removeEventListener('change', schedule);
      document.removeEventListener('click', click); document.removeEventListener('keydown', keydown);
    };
  }, []);
  return <div dangerouslySetInnerHTML={{__html:html}} />;
}
