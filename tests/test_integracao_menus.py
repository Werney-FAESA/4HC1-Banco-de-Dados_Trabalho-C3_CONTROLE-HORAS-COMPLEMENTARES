"""Testes de integração dos menus principais, relatórios, cursos, categorias e exclusão segura."""

from __future__ import annotations

import builtins
import io
import sys
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import principal
from controller.controller_categoria_atividade import Controller_Categoria_Atividade
from controller.controller_curso import Controller_Curso
from reports.relatorios import Relatorio


class _Cursor(list):
    def sort(self, campo, direcao):
        return _Cursor(sorted(self, key=lambda doc: doc[campo], reverse=direcao < 0))


class _Collection:
    def __init__(self, documentos=None):
        self.documentos = documentos or []

    def find(self, filtro, projecao=None):
        return _Cursor(deepcopy(self.documentos))

    def find_one(self, filtro, projecao=None):
        for documento in self.documentos:
            if all(documento.get(campo) == valor for campo, valor in filtro.items()):
                return deepcopy(documento)
        return None

    def insert_one(self, documento):
        self.documentos.append(deepcopy(documento))

    def update_one(self, filtro, atualizacao):
        matched = 0
        for documento in self.documentos:
            if all(documento.get(campo) == valor for campo, valor in filtro.items()):
                documento.update(atualizacao["$set"])
                matched += 1
        return type("_Result", (), {"matched_count": matched})()

    def aggregate(self, pipeline):
        return deepcopy(self.documentos)


class _FakeMongo:
    def __init__(self):
        self.db = {
            "cursos": _Collection(
                [
                    {
                        "id_curso": 1,
                        "nome_curso": "Ciencia da Computacao",
                        "horas_exigidas": 120,
                        "coordenador": "Prof. Howard Roatti",
                    }
                ]
            ),
            "categorias_atividade": _Collection(
                [
                    {
                        "_id": 1,
                        "id_categoria": 1,
                        "nome_categoria": "CURSO",
                        "limite_maximo_horas": 40,
                        "descricao": "Cursos livres",
                    }
                ]
            ),
            "administradores": _Collection(
                [
                    {
                        "id_admin": 9001,
                        "nome_admin": "Coordenador FAESA",
                        "email": "admin@faesa.br",
                        "cargo": "Coordenador de Curso",
                    }
                ]
            ),
            "alunos": _Collection(
                [
                    {
                        "matricula": 202601,
                        "nome_aluno": "Werney Ferreira Rocha",
                        "email": "werney@faesa.br",
                        "periodo": 4,
                        "id_curso": 1,
                    }
                ]
            ),
            "tickets_atividades": _Collection(
                [
                    {
                        "id_ticket": 1,
                        "matricula_aluno": 202601,
                        "id_categoria": 1,
                        "id_admin_avaliador": 9001,
                        "titulo": "Curso de Java POO",
                        "horas_solicitadas": 20,
                        "horas_validadas": 20,
                        "status": "APROVADO",
                        "observacao_admin": "Certificado validado",
                    }
                ]
            ),
        }

    def connect(self):
        pass

    def close(self):
        pass


class IntegracaoMenusECrudTest(unittest.TestCase):
    def setUp(self):
        self.fake_mongo = _FakeMongo()

    def _executar(self, entradas, funcao):
        with patch.object(builtins, "input", side_effect=entradas), redirect_stdout(
            io.StringIO()
        ):
            return funcao()

    def test_crud_curso_inserir_atualizar_e_excluir(self):
        ctrl = Controller_Curso()
        ctrl.mongo = self.fake_mongo

        novo = self._executar(
            ["2", "Sistemas de Informacao", "100", "Prof. Howard"],
            ctrl.inserir_curso,
        )
        self.assertEqual(novo.get_id_curso(), 2)

        atualizado = self._executar(
            ["2", "SI Atualizado", "110", ""],
            ctrl.atualizar_curso,
        )
        self.assertEqual(atualizado.get_nome_curso(), "SI Atualizado")
        self.assertEqual(atualizado.get_horas_exigidas(), 110)

        with patch("controller.controller_curso.excluir_registro_seguro", return_value=True) as mock_del:
            self.assertTrue(self._executar(["2"], ctrl.excluir_curso))
            mock_del.assert_called_once()

    def test_crud_categoria_inserir_atualizar_e_excluir(self):
        ctrl = Controller_Categoria_Atividade()
        ctrl.mongo = self.fake_mongo

        nova = self._executar(
            ["2", "EVENTO", "15", "Palestras e congressos"],
            ctrl.inserir_categoria,
        )
        self.assertEqual(nova.get_id_categoria(), 2)

        atualizada = self._executar(
            ["2", "EVENTO ACADEMICO", "20", ""],
            ctrl.atualizar_categoria,
        )
        self.assertEqual(atualizada.get_nome_categoria(), "EVENTO ACADEMICO")
        self.assertEqual(atualizada.get_limite_maximo_horas(), 20)

        with patch(
            "controller.controller_categoria_atividade.excluir_registro_seguro",
            return_value=True,
        ) as mock_del:
            self.assertTrue(self._executar(["2"], ctrl.excluir_categoria))
            mock_del.assert_called_once()

    def test_relatorios_executam_pipelines_sem_erros(self):
        rel = Relatorio()
        with patch("reports.relatorios.MongoQueries", return_value=self.fake_mongo):
            for metodo in (
                rel.get_relatorio_horas_por_aluno,
                rel.get_relatorio_tickets_por_categoria,
                rel.get_relatorio_tickets_por_status,
                rel.get_relatorio_tickets_detalhado,
                rel.get_relatorio_alunos_e_cursos,
                rel.get_relatorio_cursos,
                rel.get_relatorio_categorias,
                rel.get_relatorio_administradores,
            ):
                self._executar([""], metodo)

    def test_dispatchers_do_menu_principal(self):
        with patch.object(principal.relatorio, "get_relatorio_horas_por_aluno") as mock_rel:
            principal.reports(1)
            mock_rel.assert_called_once()

        with patch.object(principal.ctrl_curso, "inserir_curso") as mock_ins:
            principal.inserir(1)
            mock_ins.assert_called_once()

        with patch.object(principal.ctrl_aluno, "atualizar_aluno") as mock_atu:
            principal.atualizar(2)
            mock_atu.assert_called_once()

        with patch.object(principal.ctrl_ticket, "excluir_ticket") as mock_rem:
            principal.remover(5)
            mock_rem.assert_called_once()


if __name__ == "__main__":
    unittest.main()
