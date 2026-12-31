"""
Monitor e correção dos seletores CSS do ZapLine.

Abre o WhatsApp Web com o perfil do app e marca OK/FAIL enquanto você navega.
Para corrigir um seletor:
  1. clique nele na janela do monitor;
  2. faça Alt+Clique no elemento, no WhatsApp Web;
  3. clique na sugestão desejada para gravar no selectors.json.

Nada de conversas é salvo (LGPD-friendly). O registro de OK/FAIL fica só na memória.

Uso:
    python check_selectors.py
"""

import ctypes
import json
import os
import signal
import subprocess
import tkinter as tk
from tkinter import font as tkfont, ttk
from datetime import datetime

from selenium import webdriver
from selenium.common.exceptions import InvalidSelectorException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from urllib3.exceptions import HTTPError

os.environ['SE_FORCE_BROWSER_DOWNLOAD'] = 'true'
PROFILE_DIR = os.path.join(os.path.expanduser('~'), '.zapline', 'browser-profile')
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQUIVO = os.path.join(ROOT_DIR, 'selectors.json')
INTERVALO_MS = 700

# Paleta do terminal
FUNDO, BORDA, DESTAQUE = '#0d1117', '#30363d', '#1c2430'
TEXTO, CINZA, CIANO = '#c9d1d9', '#7d8590', '#39c5cf'
VERDE, VERMELHO, AMARELO = '#3fb950', '#ff7b72', '#e3b341'

# Instala o ouvinte (uma vez por página) e devolve a última captura, se houver.
# Lê apenas atributos do elemento clicado e dos pais, nunca o texto (LGPD).
JS = r"""
if (!window.__zl) {
  window.__zl = { result: null };
  const gerar = (alvo) => {
    const achados = new Map(); // seletor -> peso (menor = mais estável)
    const add = (sel, peso) => {
      if (!achados.has(sel) || peso < achados.get(sel)) achados.set(sel, peso);
    };
    const attr = (el, a) => {
      const v = el.getAttribute(a);
      return v ? `[${a}="${v.replace(/\\/g, '\\\\').replace(/"/g, '\\"')}"]` : null;
    };
    const botao = alvo.closest('button, [role="button"]');
    if (botao) {
      const icone = botao.querySelector('[data-icon]');
      if (icone) add(`${botao.tagName.toLowerCase()}:has(${attr(icone, 'data-icon')})`, 2);
      const use = botao.querySelector('svg use');
      const href = use && (use.getAttribute('href') || use.getAttribute('xlink:href'));
      if (href) {
        const parte = href.split('#').pop();
        if (parte) add(`${botao.tagName.toLowerCase()}:has(svg use[href*="${parte.replace(/"/g, '\\"')}"])`, 3);
      }
    }
    const pesos = { 'data-testid': 1, 'aria-label': 2, 'data-icon': 3, 'data-tab': 4, 'accept': 4 };
    for (let el = alvo, n = 0; el && el !== document.body && n < 6; el = el.parentElement, n++) {
      for (const [a, peso] of Object.entries(pesos)) {
        const s = attr(el, a);
        if (s) add(el.tagName.toLowerCase() + s, peso);
      }
      if (el.tagName.toLowerCase() === 'svg') {
        const use = el.querySelector('use');
        const href = use && (use.getAttribute('href') || use.getAttribute('xlink:href'));
        if (href) {
          const parte = href.split('#').pop();
          if (parte) add(`svg use[href*="${parte.replace(/"/g, '\\"')}"]`, 3);
        }
      }
    }
    return [...achados.entries()]
      .map(([s, peso]) => [s, document.querySelectorAll(s).length, peso])
      .sort((a, b) => (a[1] !== 1) - (b[1] !== 1) || a[2] - b[2])
      .slice(0, 8)
      .map(([s, n]) => [s, n]);
  };
  // Bloqueia o clique original para não enviar nada sem querer.
  for (const tipo of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
    window.addEventListener(tipo, (e) => {
      if (!e.altKey) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      if (tipo === 'click') window.__zl.result = gerar(e.target);
    }, true);
  }
}
const r = window.__zl.result;
window.__zl.result = null;
return r;
"""


def salvar_valor(chave, valor):
    """Atualiza uma chave no selectors.json."""
    with open(ARQUIVO, encoding='utf-8') as f:
        dados = json.load(f)
    dados[chave] = valor
    with open(ARQUIVO, 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    return valor


def gravar(chave, novo):
    """Grava no selectors.json (com backup). Em listas, o novo vai para o topo."""
    with open(ARQUIVO, encoding='utf-8') as f:
        dados = json.load(f)
    antigo = dados[chave]
    if isinstance(antigo, list):
        valor = [novo] + [s for s in antigo if s != novo]
    else:
        valor = novo
    return salvar_valor(chave, valor)


def scan(driver, selectors):
    """Conta os elementos de cada seletor na tela atual.

    Retorna {chave: {índice: quantidade}} e o conjunto de seletores inválidos.
    """
    current = {}
    invalid = set()

    for key, value in selectors.items():
        items = value if isinstance(value, list) else [value]
        current[key] = {}
        for idx, sel in enumerate(items):
            try:
                count = len(driver.find_elements(By.CSS_SELECTOR, sel))
            except InvalidSelectorException:
                invalid.add((key, idx))
                continue
            if count:
                current[key][idx] = count

    return current, invalid


def update_cache(cache, current):
    """Registra no cache os achados novos."""
    for key, matches in current.items():
        if not matches:
            continue
        entry = cache.get(key)
        known = set(entry['indices']) if entry else set()
        if set(matches) - known:
            cache[key] = {
                'indices': sorted(known | set(matches)),
                'encontrado_em': (entry or {}).get(
                    'encontrado_em', datetime.now().strftime('%d/%m %H:%M:%S')),
            }


def ativar_alta_resolucao():
    """Impede o Windows de esticar a janela (texto borrado). Chamar antes do Tk()."""
    if os.name != 'nt':
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()  # Windows antigo


class Painel:
    """Janela clicável com o estado dos seletores."""

    def __init__(self, root, driver, selectors):
        self.root, self.driver, self.selectors = root, driver, selectors
        self.cache, self.current, self.invalid = {}, {}, set()
        self.escolhido = None      # seletor clicado, aguardando Alt+Clique
        self.candidatos = []
        self.aviso = 'Clique em um seletor para corrigi-lo.'
        self.ultimo = None
        self.encerrar = False      # ligado pelo Ctrl+C

        root.title('zapline@monitor')
        escala = max(1, root.winfo_fpixels('1i') / 96)  # 150% no Windows = 1.5
        largura = min(int(840 * escala), root.winfo_screenwidth())
        altura = min(int(490 * escala), root.winfo_screenheight() - int(80 * escala))
        root.geometry(f'{largura}x{altura}')
        root.configure(bg=FUNDO)
        root.attributes('-topmost', True)  # fica visível sobre o navegador

        familias = set(tkfont.families(root))
        fonte = next((f for f in ('Cascadia Mono', 'JetBrains Mono', 'Consolas',
                                  'DejaVu Sans Mono') if f in familias), 'Courier')

        # Esquerda: informações. Direita: somente a lista.
        esquerda = tk.Frame(root, bg=FUNDO)
        esquerda.pack(side='left', fill='y')
        tk.Frame(root, bg=BORDA, width=1).pack(side='left', fill='y', pady=14)

        self.topo = self.area(esquerda, fonte, width=42, height=6)
        self.topo.pack(fill='x')
        self.rodape = self.area(esquerda, fonte, width=1, height=4)
        self.rodape.pack(side='bottom', fill='x')

        self.manual_frame = tk.Frame(esquerda, bg=FUNDO, padx=16, pady=4)
        self.manual_entry = tk.Text(
            self.manual_frame, width=1, height=3, wrap='word',
            bg=DESTAQUE, fg=TEXTO, insertbackground=VERDE,
            font=(fonte, 10), bd=0, highlightthickness=1,
            highlightbackground=BORDA, highlightcolor=CIANO,
            padx=6, pady=4,
        )
        self.manual_entry.pack(side='left', fill='x', expand=True)
        self.manual_entry.bind('<Return>', self._enter_manual)
        self.manual_btn = tk.Label(
            self.manual_frame, text=' [ salvar ]', bg=FUNDO, fg=VERDE,
            font=(fonte, 10, 'bold'), cursor='hand2',
        )
        self.manual_btn.pack(side='left', anchor='s')
        self.manual_btn.bind('<Button-1>', lambda _e: self.aplicar_manual())

        correcao_frame = tk.Frame(esquerda, bg=FUNDO)
        correcao_frame.pack(fill='both', expand=True)
        estilo = ttk.Style(root)
        estilo.theme_use('clam')
        estilo.configure(
            'Dark.Vertical.TScrollbar',
            background=BORDA, troughcolor=FUNDO, bordercolor=FUNDO,
            darkcolor=BORDA, lightcolor=BORDA, arrowcolor=CINZA, width=8,
        )
        estilo.map('Dark.Vertical.TScrollbar', background=[('active', CINZA)])
        self.correcao_scroll = ttk.Scrollbar(
            correcao_frame, orient='vertical', style='Dark.Vertical.TScrollbar',
        )
        self.correcao = self.area(correcao_frame, fonte, width=1, height=1)
        self.correcao.config(yscrollcommand=self._atualizar_scroll_correcao)
        self.correcao_scroll.config(command=self.correcao.yview)
        self.correcao.pack(side='left', fill='both', expand=True)

        self.fonte_lista = tkfont.Font(family=fonte, size=11)
        self.texto = self.area(root, fonte, width=1)
        self.texto.config(font=self.fonte_lista, wrap='none')
        self.texto.pack(side='left', fill='both', expand=True)
        self.texto.bind('<Configure>', lambda _e: self.ajustar_lista())
        self.piscar()

    def ajustar_lista(self):
        """Ajusta fonte e espaçamento para a lista caber inteira, sem rolagem."""
        linhas = max(len(self.selectors), 1)
        altura = self.texto.winfo_height() - 2 * int(str(self.texto.cget('pady')))
        for tamanho in range(11, 5, -1):
            self.fonte_lista.configure(size=tamanho)
            linha = self.fonte_lista.metrics('linespace')
            if linha * linhas <= altura:
                break
        sobra = max(0, min(linha, altura // linhas - linha))
        self.texto.config(spacing3=sobra)
        self.texto.yview_moveto(0)

    def area(self, root, fonte, **opcoes):
        """Cria um bloco de texto com as cores do terminal."""
        t = tk.Text(root, bg=FUNDO, fg=TEXTO, font=(fonte, 11), wrap='word', bd=0,
                    highlightthickness=0, padx=16, pady=10, cursor='arrow', **opcoes)
        for tag, cor in (('ok', VERDE), ('fail', VERMELHO), ('aviso', AMARELO),
                         ('cinza', CINZA), ('titulo', CIANO)):
            t.tag_config(tag, foreground=cor)
        t.tag_config('negrito', font=(fonte, 11, 'bold'))
        t.tag_config('atual', background=BORDA)
        t.tag_config('hover', background=DESTAQUE)
        return t

    def piscar(self, aceso=True):
        """Cursor piscante no rodapé."""
        self.rodape.tag_config('cursor', background=VERDE if aceso else FUNDO)
        self.root.after(530, self.piscar, not aceso)

    def link(self, texto, tag, acao, nome, t=None):
        """Escreve um trecho clicável, realçado quando o mouse passa."""
        t = t or self.texto
        t.insert('end', texto, (tag, nome))

        def entrar(_evento):
            t.config(cursor='hand2')
            t.tag_add('hover', f'{nome}.first', f'{nome}.last')

        def sair(_evento):
            t.config(cursor='arrow')
            t.tag_remove('hover', '1.0', 'end')

        t.tag_bind(nome, '<Button-1>', lambda _e: acao())
        t.tag_bind(nome, '<Enter>', entrar)
        t.tag_bind(nome, '<Leave>', sair)

    def destacar(self, chave):
        """Destaca temporariamente no navegador o(s) elemento(s) do seletor."""
        valor = self.selectors.get(chave, [])
        lista = valor if isinstance(valor, list) else [valor]
        try:
            self.driver.execute_script(
                """
                const seletores = arguments[0];
                const els = [];
                for (const sel of seletores) {
                  try {
                    for (const el of document.querySelectorAll(sel)) els.push(el);
                  } catch (e) {}
                }
                if (els.length) els[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
                for (const el of els) {
                  const prevOutline = el.style.outline;
                  const prevOffset = el.style.outlineOffset;
                  el.style.outline = '3px solid #39c5cf';
                  el.style.outlineOffset = '2px';
                  setTimeout(() => {
                    el.style.outline = prevOutline;
                    el.style.outlineOffset = prevOffset;
                  }, 2500);
                }
                return els.length;
                """,
                lista,
            )
        except (WebDriverException, HTTPError):
            pass

    def escolher(self, chave):
        self.escolhido, self.candidatos = chave, []
        self.destacar(chave)
        self.aviso = f'{chave}: agora faça Alt+Clique no elemento, no WhatsApp Web.'
        self.desenhar(topo=True)

    def cancelar(self):
        self.escolhido, self.candidatos = None, []
        self.aviso = 'Clique em um seletor para corrigi-lo.'
        self.desenhar()

    def _enter_manual(self, _e):
        self.aplicar_manual()
        return 'break'

    def _atualizar_scroll_correcao(self, first, last):
        self.correcao_scroll.set(first, last)
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.correcao_scroll.pack_forget()
        elif not self.correcao_scroll.winfo_ismapped():
            self.correcao_scroll.pack(side='right', fill='y')

    def aplicar_manual(self):
        if not self.escolhido:
            return
        novo = self.manual_entry.get('1.0', 'end').strip()
        if not novo:
            self.aviso = 'Digite um seletor CSS antes de salvar.'
            self.desenhar(topo=True)
            return
        self.aplicar(novo)

    def aplicar(self, novo):
        chave = self.escolhido
        try:
            self.selectors[chave] = gravar(chave, novo)
        except (OSError, ValueError, KeyError) as erro:
            self.aviso = f'Não consegui gravar em {ARQUIVO}: {erro!r}'
        else:
            self.cache.pop(chave, None)  # testa de novo com o seletor novo
            self.escolhido, self.candidatos = None, []
            self.manual_entry.delete('1.0', 'end')
            self.aviso = f'{chave} gravado no selectors.json.'
        self.desenhar()

    def remover_reserva(self, indice):
        chave = self.escolhido
        valor = self.selectors[chave]
        if not isinstance(valor, list) or len(valor) <= 1 or indice < 0 or indice >= len(valor):
            return
        novo = [s for i, s in enumerate(valor) if i != indice]
        try:
            self.selectors[chave] = salvar_valor(chave, novo)
        except (OSError, ValueError, KeyError) as erro:
            self.aviso = f'Não consegui gravar em {ARQUIVO}: {erro!r}'
        else:
            self.cache.pop(chave, None)
            alvo = 'principal' if indice == 0 else f'reserva {indice}'
            self.aviso = f'{chave}: {alvo} removida.'
        self.desenhar(topo=True)

    def limpar_reservas(self):
        chave = self.escolhido
        valor = self.selectors[chave]
        if not isinstance(valor, list) or len(valor) <= 1:
            return
        novo = [valor[0]]
        try:
            self.selectors[chave] = salvar_valor(chave, novo)
        except (OSError, ValueError, KeyError) as erro:
            self.aviso = f'Não consegui gravar em {ARQUIVO}: {erro!r}'
        else:
            self.cache.pop(chave, None)
            self.aviso = f'{chave}: reservas removidas.'
        self.desenhar(topo=True)

    def detalhar(self, d, chave):
        """Mostra os seletores do item e quais já foram encontrados."""
        valor = self.selectors[chave]
        lista = valor if isinstance(valor, list) else [valor]
        vistos = self.cache.get(chave, {}).get('indices', [])
        pode_remover = isinstance(valor, list) and len(lista) > 1
        d.insert('end', '│\n', 'cinza')
        for i, seletor in enumerate(lista):
            marca, tag = ('✔', 'ok') if i in vistos else ('✘', 'fail')
            papel = 'principal' if i == 0 else f'reserva {i}'
            d.insert('end', '│  ', 'cinza', f'{marca} {papel}', tag)
            if pode_remover:
                d.insert('end', '  ')
                self.link('[x]', 'fail', lambda idx=i: self.remover_reserva(idx), f'rem{i}', d)
            d.insert('end', '\n')
            d.insert('end', '│    ', 'cinza', f'{seletor}\n', 'cinza')

    def desenhar(self, topo=False):
        estado = (self.aviso, self.escolhido, self.candidatos, sorted(self.invalid),
                  {k: (v['indices'], k in self.current and bool(self.current[k]))
                   for k, v in self.cache.items()})
        if repr(estado) == self.ultimo and not topo:
            return
        self.ultimo = repr(estado)
        ok, total = len(self.cache), len(self.selectors)
        cheios = round(24 * ok / total) if total else 0

        c = self.topo
        c.config(state='normal')
        c.delete('1.0', 'end')
        c.insert('end', '● ', 'fail', '● ', 'aviso', '● ', 'ok')
        c.insert('end', '  ZAPLINE :: monitor de seletores\n\n', ('titulo', 'negrito'))
        c.insert('end', '█' * cheios, 'ok', '░' * (24 - cheios), 'cinza')
        c.insert('end', f'  {100 * ok // total if total else 0:>3}%\n\n', 'negrito')
        c.insert('end', f'✔ {ok} OK', 'ok', '   ')
        c.insert('end', f'✘ {total - ok} FAIL', 'fail', '   ')
        c.insert('end', f'∑ {total} total', 'cinza')
        c.config(state='disabled')

        r = self.rodape
        r.config(state='normal')
        r.delete('1.0', 'end')
        r.insert('end', 'zapline@monitor', ('ok', 'negrito'), ':~$ ', 'titulo')
        r.insert('end', self.aviso + ' ', 'aviso', ' ', 'cursor')
        r.config(state='disabled')

        t = self.texto
        t.config(state='normal')
        t.delete('1.0', 'end')

        d = self.correcao
        d.config(state='normal')
        d.delete('1.0', 'end')
        if self.escolhido:
            if not self.manual_frame.winfo_ismapped():
                self.manual_frame.pack(side='bottom', fill='x', after=self.rodape)
            d.insert('end', f'┌─ corrigindo {self.escolhido}\n', ('titulo', 'negrito'))
            if not self.candidatos:
                self.detalhar(d, self.escolhido)
            else:
                for i, (seletor, n) in enumerate(self.candidatos):
                    d.insert('end', '│  ', 'cinza')
                    self.link(f'[{i + 1}] {seletor}  ({n}x)', 'ok' if n == 1 else 'aviso',
                              lambda v=seletor: self.aplicar(v), f'cand{i}', d)
                    d.insert('end', '\n')
            d.insert('end', '└─ ', 'titulo')
            self.link('[ sair ]', 'fail', self.cancelar, 'cancelar', d)
            valor_sel = self.selectors[self.escolhido]
            if isinstance(valor_sel, list) and len(valor_sel) > 1:
                d.insert('end', '  ')
                self.link('[ limpar reservas ]', 'aviso', self.limpar_reservas, 'limpar_res', d)
        else:
            if self.manual_frame.winfo_ismapped():
                self.manual_frame.pack_forget()

        d.config(state='disabled')

        largura = max(map(len, self.selectors), default=0)
        for i, (chave, valor) in enumerate(self.selectors.items()):
            entry = self.cache.get(chave)
            marca, tag = (' ✔ OK  ', 'ok') if entry else (' ✘ FAIL', 'fail')
            self.link(f'{marca}  {chave:<{largura}} ', tag,
                      lambda k=chave: self.escolher(k), f'item{i}')
            if chave == self.escolhido:
                t.tag_add('atual', f'item{i}.first', f'item{i}.last')
            if entry:
                t.insert('end', f'  {entry["encontrado_em"].split()[-1]}', 'cinza')
                if self.current.get(chave):
                    t.insert('end', '  ◉', 'aviso')
            if any(k == chave for k, _ in self.invalid):
                t.insert('end', '  CSS inválido', 'aviso')
            t.insert('end', '\n')

        t.delete('end-1c linestart -1c', 'end')  # sem linha vazia no fim
        t.config(state='disabled')

    def atualizar(self):
        """Um ciclo de verificação; reagenda a si mesmo."""
        try:
            aberto = not self.encerrar and bool(self.driver.window_handles)
        except Exception:  # navegador ou ChromeDriver já não respondem
            aberto = False
        if not aberto:
            self.root.destroy()
            return

        try:
            capturado = self.driver.execute_script(JS)
            if capturado is not None and self.escolhido:
                self.candidatos = capturado
                self.aviso = (f'{self.escolhido}: clique na sugestão para gravar.' if capturado
                              else 'Sem atributos úteis. Tente Alt+Clique em outro ponto.')
                self.desenhar(topo=True)
            self.current, self.invalid = scan(self.driver, self.selectors)
            update_cache(self.cache, self.current)
            self.desenhar()
        except (WebDriverException, HTTPError):
            pass  # página recarregando; tenta no próximo ciclo

        self.root.after(INTERVALO_MS, self.atualizar)


def criar_servico():
    """No Windows, isola o ChromeDriver para o Ctrl+C não derrubá-lo antes da hora."""
    if os.name == 'nt':
        return Service(popen_kw={'creation_flags': subprocess.CREATE_NEW_PROCESS_GROUP})
    return Service()


def fechar_navegador(driver):
    """Fecha o navegador sem travar caso o ChromeDriver já tenha caído."""
    processo = getattr(driver.service, 'process', None)
    if processo is not None and processo.poll() is not None:
        return
    try:
        driver.quit()
    except Exception:
        pass


def main():
    with open(ARQUIVO, encoding='utf-8') as f:
        selectors = json.load(f)
    os.makedirs(PROFILE_DIR, exist_ok=True)

    options = Options()
    options.browser_version = 'stable'
    options.add_argument('--start-maximized')
    options.add_argument('--no-first-run')
    options.add_argument(f'--user-data-dir={PROFILE_DIR}')
    options.add_argument('--disable-infobars')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])

    driver = webdriver.Chrome(options=options, service=criar_servico())
    try:
        driver.get('https://web.whatsapp.com/')
        ativar_alta_resolucao()
        root = tk.Tk()
        painel = Painel(root, driver, selectors)
        # Ctrl+C só marca o pedido; o próximo ciclo fecha tudo em ordem.
        signal.signal(signal.SIGINT, lambda *_: setattr(painel, 'encerrar', True))
        painel.desenhar()
        root.after(INTERVALO_MS, painel.atualizar)
        root.mainloop()
    finally:
        fechar_navegador(driver)


if __name__ == '__main__':
    main()
