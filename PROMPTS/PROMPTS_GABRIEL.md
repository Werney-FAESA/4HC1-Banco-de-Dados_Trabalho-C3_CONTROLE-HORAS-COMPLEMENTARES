# Registro de Uso de IA — Membro 6 (Gabriel Antônio Galdino dos Santos)

Este arquivo registra o uso de IA como apoio ao desenvolvimento da coleção `tickets_atividades` (`src/model/ticket_atividade.py` e `src/controller/controller_ticket_atividade.py`), conforme a Observação (5) do edital da C3.

---

## Prompt #1
**Data:** 29/11/2026
**Fonte:** Claude (Anthropic) — claude.ai
**Prompt utilizado:**

 "Sou o membro 6 (Gabriel). O que preciso fazer no trabalho?"

 (Anexei os arquivos TAREFAS.md e TAREFAS_FALTANTES.md do repositório.)

 O que foi feito com a resposta: Foi feito o levantamento das responsabilidades do Membro 6 (src/model/ticket_atividade.py, src/controller/controller_ticket_atividade.py), das regras de negócio da coleção tickets_atividades e da lista de arquivos de outros membros que seriam necessários como referência.

## Prompt #2
**Data:** 29/11/2026
**Fonte:** Claude (Anthropic) — claude.ai
**Prompt utilizado:**

 (Enviei 3 prints da estrutura de pastas do repositório, sem texto adicional.)

 O que foi feito com a resposta: Foi confirmado que os arquivos do Membro 6 já existiam no repositório como esqueleto, e foi definida a lista de arquivos de referência a enviar (controller_aluno.py, aluno.py, categoria_atividade.py, administrador.py, mongo_queries.py, exclusao_segura.py e test_controller_aluno.py), além dos meus dois arquivos atuais.

## Prompt #3
**Data:** 29/11/2026
**Fonte:** Claude (Anthropic) — claude.ai
**Prompt utilizado:**

 (Enviei os arquivos test_controller_aluno.py, exclusao_segura.py, mongo_queries.py, administrador.py, categoria_atividade.py, aluno.py, controller_aluno.py, controller_ticket_atividade.py e ticket_atividade.py, sem texto adicional.)

 O que foi feito com a resposta: Foi gerado o controller_ticket_atividade.py completo (listar_tickets com $lookup em alunos, categorias_atividade e administradores; verifica_existencia; inserir_ticket com validação de aluno, categoria, administrador e do limite_maximo_horas; atualizar_ticket com update_one; excluir_ticket via excluir_registro_seguro) seguindo o padrão do controller_aluno.py, e o tests/test_controller_ticket_atividade.py com 17 testes usando MongoDB simulado. O model/ticket_atividade.py já estava completo e foi mantido.
