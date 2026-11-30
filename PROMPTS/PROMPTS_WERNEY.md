# Registro de Uso de IA — Membro 5 (Werney Ferreira Rocha)

Este arquivo registra o uso de IA como apoio ao desenvolvimento, conforme a Observação (5) do edital da C3.

---

## Prompt #1

- **Data:** 23/11/2026
- **Fonte:** Google Antigravity (Gemini)
- **Prompt utilizado:**
  > "Ola. eu fiz um trabalho para a C2 do curso em C:\PROGRAMAS\FAESA ESTUDOS\OUTROS\BANCO DE DADOS C2
  > porem não podemos fazer outra pokedex pois o professor deu ela como exemplo para a c3.
  > olhando para C:\PROGRAMAS\FAESA ESTUDOS\ControleHorasComplementares\ControleHorasComplementares
  > conseguimos usar esse trabalho de horas complementar para o trabalho de banco de dados? o grupo sera o mesmo da c2
  > verificar os arquivos das pastas que contem os editais. e verificar os links do github do professor para ver os trabalhos de exemplo."
- **O que o grupo fez com a resposta:** Analisou o edital da C3, os repositórios de exemplo do professor (`example_crud_mongo` e `banco-de-dados-faesa`) e decidiu reaproveitar a arquitetura em Python da C2 com o domínio de Controle de Horas Complementares no MongoDB.

---

## Prompt #2

- **Data:** 23/11/2026
- **Fonte:** Google Antigravity (Gemini)
- **Prompt utilizado:**
  > "vamos fazer a opção A recomendada. com a quantidade de coleçoes que melhor fica dividido para os 6 membros"
- **O que o grupo fez com a resposta:** Estruturou o projeto base (`src/`, `diagramas/`, `docker-compose.yml`, `TAREFAS.md`, `LISTA_MEMBROS_E_TAREFAS.md`, `TAREFAS_FALTANTES.md` e `PASSO_1.md`) dividindo as 5 coleções (`cursos`, `alunos`, `categorias_atividade`, `administradores`, `tickets_atividades`) e os módulos de integração entre os 6 membros para que cada integrante desenvolva e faça seus próprios commits em sua branch.

---

## Prompt #3

- **Data:** 29/11/2026
- **Fonte:** Google Antigravity (Gemini)
- **Prompt utilizado:**
  > "Ola, os outros integrantes atualizaram o programa, verifique o que foi feito e o que falta para eu completar."
  > "Gerei os PDFs. faça o redstante para eu gravar o video demonstrativo"
- **O que o grupo fez com a resposta:** Verificou a entrega de todos os 5 integrantes na branch `main`, adicionou as imagens exportadas dos diagramas (`diagramas/diagrama_logico.png` e `diagramas/diagrama_ER.png`), refinou a opção `0 - Voltar ao menu principal` nos submenus de entidades em `src/principal.py` e `src/utils/config.py`, adicionou os testes de integração em `tests/test_integracao_menus.py` (validando 34 testes), e atualizou o `README.md` e `TAREFAS_FALTANTES.md` para a gravação do vídeo demonstrativo.
