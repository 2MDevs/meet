"""Teste automático do protótipo: clica em todas as funções (computador e celular).
Uso: pip install playwright && playwright install chromium && python tests/test_prototipo.py
"""
import sys, asyncio
from pathlib import Path
from playwright.async_api import async_playwright
import os
RAIZ=Path(__file__).resolve().parent.parent
F=Path(sys.argv[1] if len(sys.argv)>1 else RAIZ/"prototipo"/"index.html").resolve().as_uri()
OUT=Path(sys.argv[2] if len(sys.argv)>2 else RAIZ/"tests"/"capturas"); OUT.mkdir(exist_ok=True); res=[]
CHROME=os.environ.get("CHROME")
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({"executable_path":CHROME} if CHROME else {}),args=["--no-sandbox"])
    ctx=await b.new_context(viewport={"width":1440,"height":900}); pg=await ctx.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e)))
    async def ok(n,c): res.append(("OK " if c else "FALHOU ")+n)
    async def toast(): return await pg.eval_on_selector("#toast","e=>e.textContent")
    async def shot(n): await pg.screenshot(path=str(OUT/f"{n}.png"))
    await pg.goto(F); await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(400)
    await ok("abre no Geral", "Geral" in await pg.inner_text(".shd"))
    await pg.click(".sv[aria-label^='Setor Marketing']"); await ok("troca para Marketing", "Marketing" in await pg.inner_text(".shd"))
    await pg.click(".sit:has-text('Kanban')"); await ok("kanban do setor só com tarefas do setor", await pg.locator(".tcard").count()==5)
    await pg.click(".sit.as:has-text('Cardápio')"); await ok("assunto pelo menu suspenso", "Cardápio" in await pg.inner_text(".h2"))
    await pg.click(".sgrp.tg"); await ok("fecha lista de assuntos", await pg.locator(".sit.as").count()==0); await pg.click(".sgrp.tg")
    await pg.click(".sit:has-text('Conversar')"); await pg.click("text=Quais tarefas estão atrasadas?"); await pg.wait_for_timeout(1500)
    await ok("chat do setor responde só do setor", await pg.locator(".alist li").count()==2)
    # sala do setor
    await ok("contador da sala", "2" in await pg.inner_text(".vch .vc"))
    await pg.click(".vch"); await pg.wait_for_timeout(400); await ok("entra na sala do setor", "Reunião de Marketing" in await pg.inner_text(".topinfo")); await ok("você aparece na sala", await pg.locator(".vmem >> text=Você").count()==1); await shot("01 sala marketing")
    await pg.click(".cc.end"); await pg.wait_for_timeout(200); await ok("ata do setor", "Marketing" in await pg.inner_text(".ata h2"))
    await pg.click("button.ghost:has-text('Voltar para a sala')")
    # trancado
    await pg.click(".sv[aria-label^='Setor Financeiro']"); await ok("diretoria entra no Financeiro", await pg.locator(".lockpg").count()==0)
    await pg.click(".uic[aria-label='Configurações da conta']"); await pg.select_option("#cc_c","Marketing"); await pg.click(".mbox .btnp:has-text('Salvar')"); await pg.keyboard.press("Escape")
    await ok("cargo Marketing vê Financeiro trancado", await pg.locator(".lockpg").count()==1); await shot("02 trancado")
    await pg.click("text=Pedir acesso"); await ok("pedir acesso", "Pedido" in await toast())
    await pg.click(".sv[aria-label^='Setor Geral']"); await pg.click(".sit:has-text('Kanban')"); await ok("Geral esconde tarefas do Financeiro", await pg.locator(".tcard:has-text('planilha de custos')").count()==0)
    await pg.click(".uic[aria-label='Configurações da conta']"); await pg.select_option("#cc_c","Diretoria"); await pg.click(".mbox .btnp:has-text('Salvar')"); await pg.keyboard.press("Escape")
    # config do setor
    await pg.click(".sv[aria-label^='Setor Operações']"); await pg.click(".shd"); await pg.click(".menu >> text=Configurações do setor"); await pg.click(".tabs >> text=Permissões")
    await pg.click(".chk input"); await ok("trancar setor", await pg.locator(".sv[aria-label*='Operações (trancado)']").count()==1)
    await pg.locator(".cargos input").nth(3).uncheck(); await shot("03 config setor"); await pg.keyboard.press("Escape")
    await pg.click(".uic[aria-label='Configurações da conta']"); await pg.select_option("#cc_c","Operações"); await pg.click(".mbox .btnp:has-text('Salvar')"); await pg.keyboard.press("Escape")
    await ok("cargo Operações barrado após tirar o cargo", await pg.locator(".lockpg").count()==1)
    await pg.click(".uic[aria-label='Configurações da conta']"); await pg.select_option("#cc_c","Diretoria"); await pg.click(".mbox .btnp:has-text('Salvar')"); await pg.keyboard.press("Escape")
    # encaminhados
    await pg.click(".sv[aria-label^='Setor Geral']"); await pg.click(".sit:has-text('Encaminhados')"); await shot("04 encaminhados")
    await pg.locator(".encit select").nth(1).select_option("exp"); await pg.locator(".encit .btnp").nth(1).click()
    await ok("encaminhar para setor", "Expansão" in await toast())
    await pg.click(".sv[aria-label^='Setor Expansão']"); await ok("assunto chegou na Expansão", await pg.locator(".sit.as:has-text('Campanha de Natal')").count()==1)
    # nova reunião + convidado
    await pg.click(".sadd:has-text('Nova reunião')"); await pg.fill("#nr_t","Visita a Campinas"); await pg.select_option("#nr_q","agendar"); await pg.fill("#nr_d","2026-12-10T15:00"); await pg.check("#nr_c"); await pg.click("text=Criar reunião")
    await ok("link de convite gerado", "reuniao.hummm.exemplo" in await pg.inner_text(".linkbox")); await shot("05 link convite")
    await pg.click(".linkbox button"); await ok("copiar link", "copiado" in await toast())
    await pg.click("button:has-text('Testar como convidado')"); await shot("06 convidado")
    await pg.click("button:has-text('Entrar na reunião')"); await ok("pede nome", "nome" in (await toast()).lower())
    await pg.fill("#gnome","Marcos"); await pg.click("button:has-text('Entrar na reunião')"); await pg.wait_for_timeout(400)
    await ok("convidado na sala sem menu", await pg.locator(".srv").is_hidden()); await ok("convidado não vê memória", await pg.locator(".tablecards").is_hidden()); await ok("nome do convidado", "Marcos" in await pg.inner_text(".seat:last-of-type .plate") or await pg.locator("text=Marcos · convidado").count()>0); await shot("07 convidado na sala")
    await pg.click(".cc.end"); await ok("convidado sai", await pg.locator("text=Você saiu da reunião").count()==1); await pg.click("text=Voltar ao protótipo")
    await ok("agendada aparece", await pg.locator(".ag:has-text('Visita a Campinas')").count()==1)
    # ata da Reunião Geral com encaminhamento
    await pg.click(".sv[aria-label^='Setor Geral']"); await pg.click(".vch"); await pg.wait_for_timeout(300); await pg.click(".cc.end"); await pg.wait_for_timeout(200)
    await ok("ata geral tem assuntos para setores", await pg.locator(".sh:has-text('Assuntos para os setores')").count()==1); await shot("08 ata geral")
    n=await pg.locator(".aitem button.cb.ok:has-text('Confirmar')").count()
    for i in range(n): await pg.locator(".aitem button.cb.ok:has-text('Confirmar')").first.click()
    await pg.locator(".aitem button.cb.ok:has-text('Enviar ao setor')").first.click()
    await pg.click("button.btnp:has-text('Publicar ata')"); await ok("ata publicada para setores", "para" in await toast())
    # kanban drags
    await pg.click(".sv[aria-label^='Setor Operações']"); await pg.click(".sit:has-text('Kanban')"); await pg.click(".seg button:has-text('Assuntos')")
    await pg.locator(".acard").first.drag_to(pg.locator(".bcol").nth(2)); await ok("arrastar assunto", "→" in await toast())
    await pg.click(".sit:has-text('Gestão')"); await pg.locator(".semresp .tcard").first.drag_to(pg.locator(".gcol").nth(1)); await ok("gestão envia", "enviada" in await toast())
    await pg.click(".sit:has-text('Memória')"); await pg.locator(".node").first.click(); await ok("memória do setor", "Operações" in await pg.inner_text(".h2")); await shot("09 memoria ops")
    # criar setor
    await pg.click(".sv.add"); await pg.fill("#ns_n","RH"); await pg.click(".mbox .btnp:has-text('Criar')"); await ok("criar setor", "RH" in await pg.inner_text(".shd"))
    await pg.click(".sit:has-text('Memória')"); await ok("memória vazia sem erro", await pg.locator(".empty2").count()==1)
    await pg.click(".uic[aria-label='Configurações da conta']"); await pg.select_option("#cc_c","Diretoria"); await pg.click(".mbox .btnp:has-text('Salvar')"); await pg.keyboard.press("Escape")
    await pg.click(".sit:has-text('Integrações')"); await pg.wait_for_timeout(300); await ok("integrações (admin)", "Atualização do sistema" in await pg.inner_text("#view"))
    await pg.click(".uic[aria-label='Configurações da conta']"); await pg.select_option("#cc_c","Marketing"); await pg.click(".mbox .btnp:has-text('Salvar')"); await pg.keyboard.press("Escape")
    await ok("integrações escondida para não admin", await pg.locator(".sit:has-text('Integrações')").count()==0)
    await ok("sem erros JS", not errs); errs and res.append(str(errs[:3]))
    # celular
    mp=await b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    await mp.goto(F); await mp.wait_for_timeout(400); await mp.screenshot(path=str(OUT/"10 cel chat.png"))
    await mp.tap(".ham"); await mp.wait_for_timeout(300); await ok("celular abre gaveta de setores", await mp.locator(".side").is_visible()); await mp.screenshot(path=str(OUT/"11 cel gaveta.png"))
    await mp.tap(".sv[aria-label^='Setor Marketing']"); await mp.tap(".sit:has-text('Kanban')"); await mp.wait_for_timeout(300); await mp.screenshot(path=str(OUT/"12 cel kanban.png")); await ok("celular navega", "Marketing" in await mp.inner_text(".h2"))
    await mp.tap(".ham"); await mp.tap(".vch"); await mp.wait_for_timeout(400); await mp.screenshot(path=str(OUT/"13 cel sala.png"))
    await mp.tap(".livemenu"); await ok("celular: menu na sala", await mp.locator(".side").is_visible())
    await b.close()
try: asyncio.run(m())
except Exception as e: res.append("PAROU: "+str(e).splitlines()[0])
print("\n".join(res))
sys.exit(1 if any(not r.startswith("OK") for r in res) else 0)
