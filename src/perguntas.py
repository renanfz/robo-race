"""Banco de perguntas dos desafios (30 perguntas, três alternativas cada)."""
from dataclasses import dataclass

TEMAS = ("variáveis", "atribuição", "tipos", "operadores", "decisões",
         "repetições", "aleatoriedade", "coleções", "funções", "estado")


@dataclass(frozen=True)
class Pergunta:
    tema: str
    enunciado: str
    alternativas: tuple
    correta: int  # índice (0, 1 ou 2) da alternativa certa
    explicacao: str


PERGUNTAS = (
    Pergunta("atribuição", "O que acontece ao executar posicao = 5 em Python?",
             ("O programa compara posicao com 5",
              "O valor 5 é guardado na variável posicao",
              "A variável posicao vira uma constante"),
             1, "O sinal = faz atribuição: guarda o valor na variável. Para comparar usamos =="),
    Pergunta("variáveis", "Depois de x = 4 e x = x + 2, quanto vale x?",
             ("4", "2", "6"),
             2, "A segunda linha lê o valor atual (4), soma 2 e guarda 6 na mesma variável."),
    Pergunta("tipos", "Qual é o tipo do valor 3.5?",
             ("float", "int", "str"),
             0, "Números com ponto decimal são float. int guarda inteiros e str guarda texto."),
    Pergunta("tipos", "O valor \"30\", escrito com aspas, é de qual tipo?",
             ("str (texto)", "int (inteiro)", "float (decimal)"),
             0, "Tudo que está entre aspas é str, mesmo que pareça um número."),
    Pergunta("operadores", "Qual operador devolve o resto de uma divisão?",
             ("%", "/", "//"),
             0, "% devolve o resto (7 % 2 vale 1). // dá o quociente inteiro e / dá a divisão decimal."),
    Pergunta("operadores", "Quanto vale 7 // 2?",
             ("3", "3.5", "4"),
             0, "// é a divisão inteira: descarta a parte decimal de 3.5 e devolve 3."),
    Pergunta("decisões", "Qual estrutura executa um bloco somente quando uma condição é verdadeira?",
             ("for", "if", "def"),
             1, "if testa uma condição e só então executa o bloco. for repete e def define função."),
    Pergunta("decisões", "Com pos = 30, a condição pos >= 30 é:",
             ("falsa, porque 30 não é maior que 30",
              "um erro de sintaxe",
              "verdadeira, porque >= também aceita valores iguais"),
             2, "O operador >= vale para maior ou igual. É a regra de chegada do jogo: alcançar ou ultrapassar 30."),
    Pergunta("repetições", "Quantas vezes o bloco de for i in range(3): é executado?",
             ("2", "3", "4"),
             1, "range(3) gera 0, 1 e 2: três valores, portanto três repetições."),
    Pergunta("repetições", "Qual repetição continua enquanto uma condição for verdadeira?",
             ("if", "while", "return"),
             1, "while testa a condição antes de cada volta e para quando ela fica falsa."),
    Pergunta("aleatoriedade", "Quais valores random.randint(1, 3) pode devolver?",
             ("somente 1 e 2", "0, 1, 2 ou 3", "1, 2 ou 3, incluindo os limites"),
             2, "randint inclui os dois limites. Por isso o movimento básico do jogo vai de 1 a 3."),
    Pergunta("coleções", "Em lista = [4, 7, 9], quanto vale lista[1]?",
             ("4", "7", "9"),
             1, "Os índices começam em 0: lista[0] é 4, lista[1] é 7 e lista[2] é 9."),
    Pergunta("coleções", "Com pos = {\"Azul\": 5}, como ler a posição do Azul?",
             ("pos[\"Azul\"]", "pos.Azul[]", "pos(\"Azul\")"),
             0, "Em um dicionário lemos o valor pela chave, entre colchetes: pos[\"Azul\"]."),
    Pergunta("funções", "Dada def dobro(n): return n * 2, quanto vale dobro(4)?",
             ("2", "6", "8"),
             2, "def cria a função e return devolve o resultado: 4 * 2 = 8."),
    Pergunta("estado", "Em uma simulação, o que chamamos de estado?",
             ("O nome do programa e a cor da janela",
              "O resultado do último sorteio apenas",
              "O conjunto de valores que descrevem a situação atual, como posições, rodada e créditos"),
             2, "O estado reúne tudo o que muda durante a simulação. Com ele é possível continuar, relatar e reproduzir o jogo."),
    Pergunta("variáveis", "Qual destes nomes de variável é válido em Python?",
             ("2robo", "robo_azul", "robo azul"),
             1, "Nomes não podem começar com número nem ter espaço. O sublinhado (_) é permitido."),
    Pergunta("atribuição", "Depois de a = 3, b = a e a = 10, quanto vale b?",
             ("3", "10", "13"),
             0, "b guardou o valor 3 que a tinha naquele momento. Mudar a depois não altera b."),
    Pergunta("tipos", "Qual é o tipo do valor True?",
             ("bool", "int", "str"),
             0, "True e False são valores lógicos, do tipo bool."),
    Pergunta("tipos", "O que acontece ao executar 5 + \"2\" em Python?",
             ("Dá 7", "Dá o texto 52", "Gera um erro de tipo"),
             2, "Python não soma número com texto e gera TypeError. Para somar, converta: 5 + int(\"2\")."),
    Pergunta("operadores", "Quanto vale 2 ** 3?",
             ("6", "8", "5"),
             1, "** é a potência: 2 ** 3 = 2 * 2 * 2 = 8."),
    Pergunta("operadores", "Quanto vale 10 % 3?",
             ("1", "3", "0"),
             0, "10 dividido por 3 dá 3 e sobra 1; % devolve esse resto."),
    Pergunta("decisões", "Com x = 5, qual destas condições é verdadeira?",
             ("x == 6", "x != 5", "x > 4"),
             2, "x > 4 é verdadeira porque 5 é maior que 4. == testa igualdade e != testa diferença."),
    Pergunta("decisões", "Em um if ... else, quando o bloco do else é executado?",
             ("Sempre, depois do if", "Quando a condição do if é falsa", "Só quando o if é verdadeiro"),
             1, "O else é o caminho alternativo: roda apenas quando a condição do if não se cumpre."),
    Pergunta("repetições", "O que o comando break faz dentro de um laço?",
             ("Pula só a volta atual", "Reinicia o laço do começo", "Encerra o laço imediatamente"),
             2, "break sai do laço na hora. Quem pula só a volta atual é o continue."),
    Pergunta("repetições", "Quantas vezes o bloco de for i in range(2, 5): é executado?",
             ("2", "3", "4"),
             1, "range(2, 5) gera 2, 3 e 4: o fim (5) não entra. São 3 voltas."),
    Pergunta("aleatoriedade", "Para que serve fixar a semente de um gerador aleatório?",
             ("Fazer o programa rodar mais rápido", "Impedir que haja sorteios",
              "Repetir a mesma sequência de sorteios"),
             2, "Com a mesma semente, os mesmos sorteios se repetem. Isso torna a simulação reproduzível."),
    Pergunta("coleções", "Qual comando adiciona o 8 ao fim de lista = [1, 2]?",
             ("lista.append(8)", "lista.add(8)", "lista[8] = 2"),
             0, "append coloca o item no fim da lista. add é de conjuntos e lista[8] = 2 dá erro."),
    Pergunta("coleções", "Quanto vale len([3, 6, 9, 12])?",
             ("3", "4", "12"),
             1, "len conta os elementos da lista: são 4."),
    Pergunta("funções", "O que uma função devolve quando não tem return?",
             ("0", "O texto vazio", "None"),
             2, "Sem return, a função devolve None, o valor que representa «nada»."),
    Pergunta("estado", "Por que o estado precisa ser atualizado a cada rodada da simulação?",
             ("Para a próxima rodada partir da situação correta", "Para o programa não fechar",
              "Para mudar a cor da pista"),
             0, "Cada rodada muda posições, créditos e benefícios. Se o estado não for atualizado, a seguinte parte de dados velhos."),
)


def validar_banco(perguntas):
    """Devolve a lista de problemas encontrados (vazia quando o banco é válido)."""
    problemas = []
    if len(perguntas) < 12:
        problemas.append(f"O banco tem {len(perguntas)} perguntas; o mínimo é 12.")
    for i, p in enumerate(perguntas, start=1):
        if len(p.alternativas) != 3:
            problemas.append(f"Pergunta {i}: precisa de exatamente 3 alternativas.")
        if p.correta not in range(len(p.alternativas)):
            problemas.append(f"Pergunta {i}: alternativa correta fora do intervalo.")
        if not p.explicacao.strip() or not p.enunciado.strip():
            problemas.append(f"Pergunta {i}: enunciado e explicação não podem ficar vazios.")
    return problemas
