import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import config, corrida


class RngFalso:
    def __init__(self, sorteios=None, movimentos=None):
        self.sorteios = sorteios or [1]
        self.movimentos = movimentos or [1]
        self.indice_sorteio = 0
        self.indice_movimento = 0

    def randint(self, minimo, maximo):
        valor = self.sorteios[self.indice_sorteio]
        self.indice_sorteio += 1
        return valor

    def randrange(self, minimo, maximo):
        valor = self.movimentos[self.indice_movimento]
        self.indice_movimento += 1
        return valor


class TestesCorrida(unittest.TestCase):
    def criar_rng_evento(self, nome_evento, movimento=1):
        for indice, evento in enumerate(config.EVENTOS):
            if evento["nome"] == nome_evento:
                sorteio = 1
                for evento_anterior in config.EVENTOS[:indice]:
                    sorteio += evento_anterior["probabilidade"]
                return RngFalso([sorteio], [movimento])
        raise ValueError("Evento de teste desconhecido: " + nome_evento)

    def verificar_deslocamento_evento(self, nome_evento, esperado, movimento=1):
        rng = self.criar_rng_evento(nome_evento, movimento)
        self.assertEqual(
            corrida.calcular_deslocamento(nome_evento, rng), esperado
        )

    def test_configuracao_soma_probabilidades(self):
        total = 0
        for evento in config.EVENTOS:
            total += evento["probabilidade"]
        self.assertEqual(total, 100)

    def test_sortear_evento_em_cada_faixa(self):
        for evento in config.EVENTOS:
            rng = self.criar_rng_evento(evento["nome"])
            self.assertEqual(corrida.sortear_evento(rng), evento["nome"])

    def test_calcular_deslocamento_de_cada_evento(self):
        self.verificar_deslocamento_evento("Normal", 2, 2)
        self.verificar_deslocamento_evento("Pane", 0, 2)
        self.verificar_deslocamento_evento("Turbo", 5, 2)
        self.verificar_deslocamento_evento("Super Turbo", 8, 2)
        self.verificar_deslocamento_evento("Óleo", 0, 2)
        self.verificar_deslocamento_evento("Buraco", -1, 2)

    def test_pane_nao_sorteia_movimento(self):
        rng = RngFalso([51], [])
        self.assertEqual(corrida.calcular_deslocamento("Pane", rng), 0)
        self.assertEqual(rng.indice_movimento, 0)

    def test_oleo_e_buraco_podem_ter_deslocamento_negativo(self):
        self.verificar_deslocamento_evento("Óleo", -1, 1)
        self.verificar_deslocamento_evento("Buraco", -2, 1)

    def test_oleo_com_piso_em_zero(self):
        robo = {"nome": "Azul", "posicao": 1}
        registro = corrida.mover_robo(
            robo, "Óleo", self.criar_rng_evento("Óleo", 1), False
        )
        self.assertEqual(robo["posicao"], 0)
        self.assertEqual(registro["avanco_recuo"], -1)

    def test_buraco_perto_de_zero(self):
        robo = {"nome": "Azul", "posicao": 1}
        corrida.mover_robo(
            robo, "Buraco", self.criar_rng_evento("Buraco", 1), False
        )
        self.assertEqual(robo["posicao"], 0)

    def test_posicao_nunca_fica_negativa(self):
        robo = {"nome": "Azul", "posicao": 0}
        corrida.mover_robo(
            robo, "Buraco", self.criar_rng_evento("Buraco", 1), False
        )
        self.assertGreaterEqual(robo["posicao"], 0)

    def test_verificar_chegada_exata_e_acima(self):
        robos = [
            {"nome": "Azul", "posicao": 29},
            {"nome": "Vermelho", "posicao": 30},
            {"nome": "Verde", "posicao": 34},
        ]
        self.assertEqual(
            corrida.verificar_chegada(robos), ["Vermelho", "Verde"]
        )

    def test_empate_de_dois_robos(self):
        estado = corrida.criar_estado(["Azul", "Vermelho"], 0)
        estado["robos"][0]["posicao"] = 29
        estado["robos"][1]["posicao"] = 29
        rng = RngFalso([1, 1], [1, 2])

        resultado = corrida.processar_rodada(estado, rng)

        self.assertEqual(resultado["vencedores"], ["Azul", "Vermelho"])
        self.assertTrue(estado["terminou"])

    def test_empate_de_tres_robos_com_posicoes_diferentes(self):
        estado = corrida.criar_estado(["Azul", "Vermelho", "Verde"], 0)
        estado["robos"][0]["posicao"] = 29
        estado["robos"][1]["posicao"] = 29
        estado["robos"][2]["posicao"] = 29
        rng = RngFalso([1, 1, 1], [1, 2, 3])

        resultado = corrida.processar_rodada(estado, rng)

        self.assertEqual(resultado["vencedores"], ["Azul", "Vermelho", "Verde"])
        posicoes = []
        for robo in estado["robos"]:
            posicoes.append(robo["posicao"])
        self.assertEqual(posicoes, [30, 31, 32])

    def test_vitoria_unica(self):
        estado = corrida.criar_estado(["Azul", "Vermelho", "Verde"], 0)
        estado["robos"][0]["posicao"] = 29
        rng = RngFalso([1, 51, 51], [1, 1])

        resultado = corrida.processar_rodada(estado, rng)

        self.assertEqual(resultado["vencedores"], ["Azul"])
        self.assertTrue(estado["terminou"])

    def test_pane_com_turbo_comprado(self):
        estado = corrida.criar_estado(["Azul", "Vermelho"], 0)
        estado["beneficio_equipado"] = "Turbo"
        rng = RngFalso([51, 1], [1])

        resultado = corrida.processar_rodada(estado, rng)

        self.assertEqual(estado["robos"][0]["posicao"], 3)
        self.assertEqual(resultado["robos"][0]["evento_efetivo"], "Pane")
        self.assertEqual(
            resultado["robos"][0]["efeito_beneficio"], "turbo_aplicado"
        )
        self.assertIsNone(estado["beneficio_equipado"])

    def test_turbo_comprado_com_evento_positivo(self):
        estado = corrida.criar_estado(["Azul", "Vermelho"], 0)
        estado["beneficio_equipado"] = "Turbo"
        rng = RngFalso([1, 1], [2, 1])

        corrida.processar_rodada(estado, rng)

        self.assertEqual(estado["robos"][0]["posicao"], 5)

    def test_escudo_bloqueia_pane_oleo_e_buraco(self):
        for nome_evento in ["Pane", "Óleo", "Buraco"]:
            with self.subTest(evento=nome_evento):
                estado = corrida.criar_estado(["Azul", "Vermelho"], 0)
                estado["beneficio_equipado"] = "Escudo"
                rng = self.criar_rng_evento(nome_evento, 1)
                rng.sorteios.extend([1])
                rng.movimentos.extend([1])

                resultado = corrida.processar_rodada(estado, rng)

                registro = resultado["robos"][0]
                self.assertEqual(registro["evento_sorteado"], nome_evento)
                self.assertEqual(registro["evento_efetivo"], "Normal")
                self.assertEqual(estado["robos"][0]["posicao"], 1)
                self.assertEqual(
                    registro["efeito_beneficio"],
                    "escudo_bloqueou_obstaculo",
                )

    def test_escudo_consumido_sem_obstaculo(self):
        estado = corrida.criar_estado(["Azul", "Vermelho"], 0)
        estado["beneficio_equipado"] = "Escudo"
        rng = RngFalso([1, 51], [2])

        resultado = corrida.processar_rodada(estado, rng)

        registro = resultado["robos"][0]
        self.assertEqual(registro["evento_efetivo"], "Normal")
        self.assertEqual(
            registro["efeito_beneficio"], "escudo_consumido_sem_necessidade"
        )
        self.assertIsNone(estado["beneficio_equipado"])

    def test_turbo_com_buraco_aplica_bonus_depois_do_piso(self):
        estado = corrida.criar_estado(["Azul", "Vermelho"], 0)
        estado["beneficio_equipado"] = "Turbo"
        estado["robos"][0]["posicao"] = 1
        rng = RngFalso([91, 1], [1, 1])

        corrida.processar_rodada(estado, rng)

        self.assertEqual(estado["robos"][0]["posicao"], 3)

    def test_indice_de_jogador_invalido(self):
        with self.assertRaises(ValueError):
            corrida.criar_estado(["Azul", "Vermelho", "Verde"], 3)
        with self.assertRaises(ValueError):
            corrida.criar_estado(["Azul", "Vermelho", "Verde"], -1)

    def test_frequencia_dos_eventos_com_semente_fixa(self):
        rng = random.Random(42)
        contagens = {}
        quantidade_sorteios = 10000

        for evento in config.EVENTOS:
            contagens[evento["nome"]] = 0

        for _ in range(quantidade_sorteios):
            nome_evento = corrida.sortear_evento(rng)
            contagens[nome_evento] += 1

        for evento in config.EVENTOS:
            frequencia_esperada = evento["probabilidade"] / 100
            frequencia_observada = (
                contagens[evento["nome"]] / quantidade_sorteios
            )
            self.assertAlmostEqual(
                frequencia_observada, frequencia_esperada, delta=0.02
            )


if __name__ == "__main__":
    unittest.main()
