import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import beneficios, desafios
from src.corrida import criar_estado, processar_rodada


class RngFalso:
    def __init__(self, indice=0):
        self.indice = indice

    def randrange(self, limite):
        return self.indice % limite


class TestesDesafiosBeneficios(unittest.TestCase):
    def setUp(self):
        self.estado = criar_estado(["Azul", "Vermelho", "Verde"], 0)
        self.pergunta = {
            "id": 1,
            "pergunta": "Qual é a resposta?",
            "alternativas": {"A": "Certa", "B": "Errada"},
            "resposta": "A",
            "explicacao": "A alternativa A é correta.",
        }

    def test_resposta_correta_ganha_credito_e_acerto(self):
        resultado = desafios.responder_desafio(
            self.estado, self.pergunta, "a"
        )

        self.assertEqual(resultado["resultado"], "acerto")
        self.assertTrue(resultado["acertou"])
        self.assertEqual(resultado["explicacao"], "A alternativa A é correta.")
        self.assertEqual(self.estado["creditos"], 1)
        self.assertEqual(self.estado["acertos"], 1)
        self.assertEqual(self.estado["creditos_ganhos_rodada"], 1)

    def test_resposta_errada_nao_pune(self):
        resultado = desafios.responder_desafio(
            self.estado, self.pergunta, "B"
        )

        self.assertEqual(resultado["resultado"], "erro")
        self.assertFalse(resultado["acertou"])
        self.assertEqual(self.estado["creditos"], 0)
        self.assertEqual(self.estado["acertos"], 0)

    def test_nao_responder_nao_altera_estado(self):
        desafios.sortear_pergunta(
            self.estado, [self.pergunta], RngFalso()
        )

        self.assertEqual(self.estado["creditos"], 0)
        self.assertEqual(self.estado["perguntas_respondidas"], [])
        self.assertEqual(self.estado["acertos"], 0)

    def test_repeticao_de_resposta_na_mesma_rodada_bloqueada(self):
        desafios.responder_desafio(self.estado, self.pergunta, "A")
        resultado = desafios.responder_desafio(
            self.estado, self.pergunta, "B"
        )

        self.assertEqual(resultado["resultado"], "bloqueada")
        self.assertIsNone(resultado["acertou"])
        self.assertEqual(self.estado["creditos"], 1)
        self.assertEqual(self.estado["acertos"], 1)

    def test_nova_rodada_permite_outra_resposta(self):
        desafios.responder_desafio(self.estado, self.pergunta, "A")
        processar_rodada(self.estado, random.Random(10))

        resultado = desafios.responder_desafio(
            self.estado, self.pergunta, "A"
        )

        self.assertEqual(resultado["resultado"], "acerto")
        self.assertEqual(self.estado["creditos"], 2)

    def test_carregar_banco_json(self):
        caminho = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "dados",
            "perguntas.json",
        )
        banco = desafios.carregar_banco(caminho)

        self.assertEqual(len(banco), 2)
        self.assertIn("explicacao", banco[0])

    def test_sortear_pergunta_sem_repetir_ate_esgotar(self):
        estado = criar_estado(["Azul"], 0)
        banco = [self.pergunta, dict(self.pergunta, id=2)]
        rng = RngFalso()

        primeira = desafios.sortear_pergunta(estado, banco, rng)
        segunda = desafios.sortear_pergunta(estado, banco, rng)
        terceira = desafios.sortear_pergunta(estado, banco, rng)

        self.assertNotEqual(primeira["id"], segunda["id"])
        self.assertEqual(terceira["id"], primeira["id"])

    def test_compra_com_saldo_insuficiente(self):
        ok, mensagem = beneficios.comprar_beneficio(self.estado, "Turbo")

        self.assertFalse(ok)
        self.assertIn("insuficiente", mensagem)
        self.assertEqual(self.estado["creditos"], 0)
        self.assertIsNone(self.estado["beneficio_equipado"])

    def test_compra_desconta_custo_e_registra_gasto(self):
        self.estado["creditos"] = 3
        ok, mensagem = beneficios.comprar_beneficio(self.estado, "Turbo")

        self.assertTrue(ok)
        self.assertIn("destinados", mensagem)
        self.assertEqual(self.estado["creditos"], 1)
        self.assertEqual(self.estado["creditos_gastos_rodada"], 2)
        self.assertEqual(self.estado["saldo_inicial_rodada"], 3)
        self.assertEqual(
            self.estado["saldo_inicial_rodada"]
            + self.estado["creditos_ganhos_rodada"]
            - self.estado["creditos_gastos_rodada"],
            self.estado["creditos"],
        )

    def test_segundo_beneficio_recusado(self):
        self.estado["creditos"] = 5
        ok_primeiro, mensagem_primeiro = beneficios.comprar_beneficio(
            self.estado, "Turbo"
        )
        ok_segundo, mensagem_segundo = beneficios.comprar_beneficio(
            self.estado, "Escudo"
        )

        self.assertTrue(ok_primeiro, mensagem_primeiro)
        self.assertFalse(ok_segundo)
        self.assertIn("Já há", mensagem_segundo)
        self.assertEqual(self.estado["creditos"], 3)
        self.assertEqual(self.estado["creditos_gastos_rodada"], 2)

    def test_contabilidade_dos_creditos_aparece_no_historico(self):
        self.estado["creditos"] = 3
        desafios.responder_desafio(self.estado, self.pergunta, "A")
        beneficios.comprar_beneficio(self.estado, "Turbo")

        resultado = processar_rodada(self.estado, random.Random(10))

        self.assertEqual(resultado["saldo_inicial_rodada"], 3)
        self.assertEqual(resultado["creditos_ganhos_rodada"], 1)
        self.assertEqual(resultado["creditos_gastos_rodada"], 2)
        self.assertEqual(resultado["saldo_restante_rodada"], 2)


if __name__ == "__main__":
    unittest.main()
