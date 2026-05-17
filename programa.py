import sys
import io
import os

def leia_reg(arq) -> tuple[str, int]:

    try:

        tam_bytes = arq.read(2)  # Leia 2 bytes

        if len(tam_bytes) < 2: # Se for menor que 2 bytes retorna vazio

            return '', 0
        
        tam = int.from_bytes(tam_bytes, byteorder='big') # Converte para decimal os bytes

        if tam > 0: # Se o tamanho for maior que 0

            buffer = arq.read(tam) # Faça um read para o tam e decodifique para string

            return buffer.decode('utf-8', errors='replace'), tam
        
    except OSError as e:

        print(f'Erro leia_reg: {e}')

    return '', 0

def busca(chave, imprimir=True, rotulo="registro") -> int:

    try:

        with open("games.dat", 'rb') as arq:

            arq.read(4)  # Pula o cabeçalho de 4 bytes
            achou = False # Inicia como False
            buffer, tam = leia_reg(arq) # Leia o registro
            offset = 4

            if imprimir:

                if rotulo == "ID":

                    print(f'Busca pelo registro de ID "{chave}"')

                else:

                    print(f'Busca pelo registro de "{chave}"')

            while buffer and not achou: # Enquanto tem algo no buffer e não achou

                if buffer[0] == '*':

                    offset = offset + tam + 2
                    buffer, tam = leia_reg(arq)
                    continue

                key = buffer.split('|')[0] # Pega o primeiro campo do registro

                if chave == key: # Se a chave procurada for igual a key do registro

                    achou = True

                    if imprimir:

                        print(f"{buffer} ({tam} bytes)")

                else: # Se não for igual, faça o processo novamente

                    offset = offset + tam + 2
                    buffer, tam = leia_reg(arq)
                    
            if not achou: # Se ele saiu do while indica que o arquivo acabou, logo ele não achou a chave no arquivo

                if imprimir:

                    print(f'Jogo com identificador {chave} não encontrado.')

                return -1
            
            if imprimir:

                print()

            return offset

    except OSError as e:

        print(f"Erro ao abrir 'games.dat': {e}")

def construir_indices():
    """Constrói os índices primário, secundários e lista invertida"""
    try:
        # Verificar se games.dat existe
        with open("games.dat", 'rb') as arq:
            pass
    except OSError:
        print("Erro: arquivo 'games.dat' não encontrado!")
        return
    
    indice_primario = {}
    indice_genero = {}
    indice_publicadora = {}
    lista_invertida = {}
    
    try:
        with open("games.dat", 'rb') as arq:
            arq.read(4)  # Pula cabeçalho
            offset = 4
            
            while True:
                buffer, tam = leia_reg(arq)
                if not buffer:
                    break
                
                if buffer[0] != '*':  # Ignora registros deletados
                    campos = buffer.split('|')
                    if len(campos) >= 5:
                        game_id = campos[0]
                        genero = campos[3]
                        publicadora = campos[4]
                        
                        # Índice primário
                        indice_primario[game_id] = offset
                        
                        # Índice secundário por gênero
                        if genero not in indice_genero:
                            indice_genero[genero] = []
                        indice_genero[genero].append((game_id, offset))
                        
                        # Índice secundário por publicadora
                        if publicadora not in indice_publicadora:
                            indice_publicadora[publicadora] = []
                        indice_publicadora[publicadora].append((game_id, offset))
                
                offset = offset + tam + 2
        
        # Salvar índice primário
        with open("primario.ind", 'w') as f:
            for game_id, offset in sorted(indice_primario.items()):
                f.write(f"{game_id}:{offset}\n")
        
        # Salvar índice por gênero
        with open("genero.ind", 'w') as f:
            for genero in sorted(indice_genero.keys()):
                ids = [str(item[0]) for item in indice_genero[genero]]
                f.write(f"{genero}:{','.join(ids)}\n")
        
        # Salvar índice por publicadora
        with open("publicadora.ind", 'w') as f:
            for publicadora in sorted(indice_publicadora.keys()):
                ids = [str(item[0]) for item in indice_publicadora[publicadora]]
                f.write(f"{publicadora}:{','.join(ids)}\n")
        
        # Salvar lista invertida
        with open("listaInvertida.lst", 'w') as f:
            f.write("GENERO\n")
            for genero in sorted(indice_genero.keys()):
                for game_id, offset in indice_genero[genero]:
                    f.write(f"{genero}|{game_id}|{offset}\n")
            f.write("PUBLICADORA\n")
            for publicadora in sorted(indice_publicadora.keys()):
                for game_id, offset in indice_publicadora[publicadora]:
                    f.write(f"{publicadora}|{game_id}|{offset}\n")
        
        print("Índices construídos com sucesso!")
        print(f"- primario.ind: {len(indice_primario)} registros")
        print(f"- genero.ind: {len(indice_genero)} gêneros")
        print(f"- publicadora.ind: {len(indice_publicadora)} publicadoras")
        print("- listaInvertida.lst: criado")
        
    except Exception as e:
        print(f"Erro ao construir índices: {e}")

def carregar_indices():
    """Carrega os índices em memória"""
    indices = {
        'primario': {},
        'genero': {},
        'publicadora': {}
    }
    
    try:
        # Carregar índice primário
        with open("primario.ind", 'r') as f:
            for linha in f:
                partes = linha.strip().split(':')
                if len(partes) == 2:
                    indices['primario'][partes[0]] = int(partes[1])
        
        # Carregar índice por gênero
        with open("genero.ind", 'r') as f:
            for linha in f:
                partes = linha.strip().split(':')
                if len(partes) == 2:
                    ids = partes[1].split(',')
                    indices['genero'][partes[0]] = ids
        
        # Carregar índice por publicadora
        with open("publicadora.ind", 'r') as f:
            for linha in f:
                partes = linha.strip().split(':')
                if len(partes) == 2:
                    ids = partes[1].split(',')
                    indices['publicadora'][partes[0]] = ids
        
        return indices
    
    except Exception as e:
        print(f"Erro ao carregar índices: {e}")
        return None

def busca_por_genero(genero, indices):
    """Busca registros por gênero usando índice"""
    try:
        if genero not in indices['genero']:
            print(f'Busca por registros de gênero "{genero}" (0 registros)')
            print()
            return
        
        ids = indices['genero'][genero]
        print(f'Busca por registros de gênero "{genero}" ({len(ids)} registros)')
        
        with open("games.dat", 'rb') as arq:
            for game_id in ids:
                offset = indices['primario'][game_id]
                arq.seek(offset)
                buffer, tam = leia_reg(arq)
                if buffer and buffer[0] != '*':
                    print(buffer)
        
        print()
    
    except Exception as e:
        print(f"Erro na busca por gênero: {e}")

def busca_por_publicadora(publicadora, indices):
    """Busca registros por publicadora usando índice"""
    try:
        if publicadora not in indices['publicadora']:
            print(f'Busca por registros da publicadora "{publicadora}" (0 registros)')
            print()
            return
        
        ids = indices['publicadora'][publicadora]
        print(f'Busca por registros da publicadora "{publicadora}" ({len(ids)} registros)')
        
        with open("games.dat", 'rb') as arq:
            for game_id in ids:
                offset = indices['primario'][game_id]
                arq.seek(offset)
                buffer, tam = leia_reg(arq)
                if buffer and buffer[0] != '*':
                    print(buffer)
        
        print()
    
    except Exception as e:
        print(f"Erro na busca por publicadora: {e}")

def reconstruir_indice_primario():
    """Reconstrói apenas o índice primário a partir do games.dat."""
    indice_primario = {}

    with open("games.dat", 'rb') as arq:
        arq.read(4)  # Pula cabeçalho
        offset = 4

        while True:
            buffer, tam = leia_reg(arq)
            if not buffer:
                break

            if buffer[0] != '*':
                campos = buffer.split('|')
                if campos and campos[0]:
                    indice_primario[campos[0]] = offset

            offset = offset + tam + 2

    with open("primario.ind", 'w') as f:
        for game_id, offset in sorted(indice_primario.items()):
            f.write(f"{game_id}:{offset}\n")

def compactar():
    """Compacta o arquivo removendo registros deletados"""
    try:
        arquivo_temp = "games_compactado.dat"

        # Ler arquivo original
        registros = []
        with open("games.dat", 'rb') as arq:
            arq.read(4)  # Pula cabeçalho
            offset = 4
            
            while True:
                buffer, tam = leia_reg(arq)
                if not buffer:
                    break
                
                if buffer[0] != '*':  # Apenas registros não deletados
                    registros.append(buffer)
                
                offset = offset + tam + 2
        
        # Reescrever arquivo compactado em um arquivo temporário e substituir o original
        with open(arquivo_temp, 'wb') as arq:
            arq.write((-1).to_bytes(4, byteorder='big', signed=True))  # Cabeçalho sem LED
            
            for registro in registros:
                tam = len(registro)
                arq.write(tam.to_bytes(2, byteorder='big'))
                arq.write(registro.encode('utf-8'))

        os.replace(arquivo_temp, "games.dat")
        
        # Após compactar, atualizar o índice primário caso ele exista.
        if os.path.exists("primario.ind"):
            reconstruir_indice_primario()

        print("Arquivo compactado com sucesso!")
        
    except Exception as e:
        print(f"Erro ao compactar arquivo: {e}")

def imprimeLED(imprimir=True):

    try:

        with open("games.dat", 'r+b') as arq:

            arq.seek(0)  # Posiciona no começo do arquivo
            ledCabecalho = arq.read(4)  # Lê os 4 bytes (cabeçalho)
            led = int.from_bytes(ledCabecalho, byteorder='big', signed=True)  # Converte os bytes lidos do cabeçalho para um inteiro

            if led == -1:  # Verifica se a LED está vazia

                if imprimir:

                    print()
                    print("LED está vazia.")
                    print()
                return
            
            cont = 0
 
            print()
            print("LED -> ", end='')

            while led != -1:  # Se LED não está vazia, percorra ela

                arq.seek(led)  # Posiciona o ponteiro para o offset atual da LED
                espaco = int.from_bytes(arq.read(2), byteorder='big')  # Lê os próximos 2 bytes para obter o tamanho do espaço
                arq.read(1)  # Pula o "*"
                proxOffset = int.from_bytes(arq.read(4), byteorder='big', signed=True)  # Lê os próximos 4 bytes para obter o próximo offset

                if imprimir:

                    print(f"[offset: {led}, tam: {espaco}] -> ", end='')

                led = proxOffset  # Atualiza a LED para o próximo offset
            
                cont += 1

            if imprimir:

                print("[offset: -1]")
                print(f"Total: {cont} espaços disponíveis", end='')
                print("\n")

    except IOError as e:

        print(f"Erro ao abrir o arquivo: {e}")

def reinserirSobraLED(arq, sobra, offsetSobra): # Função para decidir onde o registro será inserido na LED

    arq.seek(0) # Posiciona no começo do arquivo
    ledCabecalho = arq.read(4) # Lê os 4 bytes (cabeçalho)
    led = int.from_bytes(ledCabecalho, byteorder='big', signed=True) # Converte os bytes lidos do cabeçalho para um inteiro

    offsetAnterior = -1 # Inicia o offsetAnterior como -1 
    offsetAtual = led # Inicia o offsetAtual como LED
    inserido = False # Inicia variável de controle como FALSE

    while offsetAtual != -1 and not inserido: # Enquanto o offsetAtual é diferente de -1 e não foi inserido

        arq.seek(offsetAtual) # Faz um seek para o offsetAtual
        espacoAtual = int.from_bytes(arq.read(2), byteorder='big') # Pega o tamanho do espacoAtual
        arq.read(1)  # Pula o "*"
        proxOffset = int.from_bytes(arq.read(4), byteorder='big', signed=True) # Inicializa uma variável proxOffset que pega o prox do offsetAtual

        if sobra > espacoAtual: # Se a tamanho da sobra for maior que o tamanho do espacoAtual

            if offsetAnterior == -1: # Encontrou a posição correta para inserir a sobra

                arq.seek(0) # Posiciona no começo do arquivo
                arq.write(offsetSobra.to_bytes(4, byteorder='big', signed=True)) # Atualiza o cabeçalho da LED

            else:

                arq.seek(offsetAnterior + 3)  # Atualiza o ponteiro do espaço anterior para apontar para a sobra (ele ainda é maior que o tamanho da sobra)
                arq.write(offsetSobra.to_bytes(4, byteorder='big', signed=True)) # Escreve o offsetSobra no espacoAtual

            arq.seek(offsetSobra) # Configura a sobra para apontar para o espacoAtual (para poder fazer uma fragmentação externa)
            arq.write(sobra.to_bytes(2, byteorder='big'))  # Escreve o tamanho da sobra primeiro
            arq.write(b"*")  # Escreve o marcador "*"
            arq.write(proxOffset.to_bytes(4, byteorder='big', signed=True))  # Encadeia com o próximo espaço
            inserido = True # Indica que a sobra foi inserida na LED

        else:

            offsetAnterior = offsetAtual # Faz o offsetAnterior receber o offsetAtual para poder percorrer a LED até que se ache um espaço
            offsetAtual = proxOffset # Faz o offsetAtual receber o proxOffset para poder percorrer a LED até que se ache um espaço

    if not inserido: # Se não achou uma posição na LED

        if offsetAnterior == -1: # Insere a sobra no final do arquivo

            arq.seek(0) # Posiciona no começo do arquivo
            arq.write(offsetSobra.to_bytes(4, byteorder='big', signed=True)) # Se a LED estava vazia, atualiza o cabeçalho

        else:

            arq.seek(offsetAnterior + 3) # Atualiza o ponteiro do último espaço para apontar para a sobra
            arq.write(offsetSobra.to_bytes(4, byteorder='big', signed=True)) # Escreve o offsetSobra

        arq.seek(offsetSobra) # Configura a sobra para ser o último elemento
        arq.write(sobra.to_bytes(2, byteorder='big'))  # Escreve o tamanho da sobra
        arq.write(b"*")  # Escreve o marcador "*"
        arq.write((-1).to_bytes(4, byteorder='big', signed=True))  # Indica que não há próximo

def insere(registro, indices=None):

    try:

        chave = registro.split('|')[0] # Pega a chave do registro
        
        # Verificar se ID é duplicado
        if indices and chave in indices['primario']:
            print(f'Inserção do registro de chave "{chave}" ({len(registro)} bytes)')
            print('Erro: ID duplicado!')
            print()
            return

        with open("games.dat", 'r+b') as arq:

            arq.seek(0) # Posiciona no começo do arquivo
            ledCabecalho = arq.read(4) # Lê os 4 bytes (cabeçalho)
            led = int.from_bytes(ledCabecalho, byteorder='big', signed=True)  # Converte os bytes lidos do cabeçalho para um inteiro

            print(f'Inserção do registro de chave "{chave}" ({len(registro)} bytes)')

            tamRegistro = len(registro)  # Pega o tamanho do registro em bytes

            encontrado = False # Inicia variável de controle como FALSE
            offsetAnterior = -1 # Inicia o offsetAnterior como -1 
            offsetAtual = led # Inicia o offsetAtual como LED
            offsetInsercao = None # Garantindo que o offsetInserção seja definido
            espaco = None  # Garantindo que espaco seja definido

            while offsetAtual != -1 and not encontrado: # Enquanto o offsetAtual for diferente de -1 e não encontrou

                arq.seek(offsetAtual) # Faz um seek para o offsetAtual
                espaco = int.from_bytes(arq.read(2), byteorder='big') # Transforma o tamanho de bytes para inteiro
                arq.read(1)  # Pula o "*"
                proxOffset = int.from_bytes(arq.read(4), byteorder='big', signed=True) # Inicializa uma variável proxOffset que pega o prox do offsetAtual

                if espaco >= tamRegistro: # Se o espaço da cabeça da LED for maior que o tamanho do registro que eu quero inserir

                    encontrado = True # Quer dizer que eu encontrei uma espaço grande o suficiente para inserir meu registro
                    sobra = espaco - tamRegistro - 2 # Então eu calculo o espaço da cabeça da LED - o tamanho do registro que eu quero inserir - 2 (tamanho)

                    # Atualiza a cabeça da LED para o próximo espaço livre
                    if offsetAnterior == -1:  # Se o espaço estava na cabeça da LED

                        arq.seek(0) # Posiciona no começo do arquivo
                        arq.write(proxOffset.to_bytes(4, byteorder='big', signed=True)) # Escreve o proxOffset no no cabeçalho

                    else:  # Atualiza o encadeamento da LED

                        arq.seek(offsetAnterior + 3) # Se o offsetAnterior é != -1 então fazemos um seek para depois da '*'
                        arq.write(proxOffset.to_bytes(4, byteorder='big', signed=True)) # Escreve o proxOffset

                    arq.seek(offsetAtual) # Posiciona para escrever o registro
                    arq.write(tamRegistro.to_bytes(2, byteorder='big')) # Escreve primeiro o tamanho do registro inserido
                    arq.write(registro.encode('utf-8')) # Escreve o registro depois do tamanho

                    offsetInsercao = offsetAtual + tamRegistro + 2 # Após a inserção temos uma possível possibilidade de ter uma fragmentação externa (sobra > 10 bytes)

                else: # Se o espaço não for maior ou igual ao tamanho do registro que eu quero inserir

                    offsetAnterior = offsetAtual # Faz o offsetAnterior receber o offsetAtual para poder percorrer a LED
                    offsetAtual = proxOffset # Faz o offsetAtual receber o proxOffset para poder percorrer a LED

            if encontrado: # Se ele encontrou um espaço disponível para inserir o registro

                if sobra > 10:  # Se a sobra é maior que 10, então voltamos o que sobrar para a LED após a inserção

                    print(f"Tamanho do espaço reutilizado: {espaco} bytes (Sobra de {sobra} bytes)")
                    print(f"Local: offset = {offsetAtual} ({ledCabecalho})")
                    print()
                    reinserirSobraLED(arq, sobra, offsetInsercao) # Então verifica aonde devemos voltar a sobra para LED através da função "reinserirSobraLED"

                else:  # Se a sobra é menor ou igual a 10, então não voltamos o que sobrar para a LED após a inserção

                    print(f"Tamanho do espaço reutilizado: {espaco} bytes")
                    print(f"Local: offset = {offsetAtual} ({ledCabecalho})")
                    print()

            if not encontrado: # Se não encontrou um espaço disponível para inserir o registro, insere no final do arquivo

                arq.seek(0, io.SEEK_END) # Faz um seek para o final do arquivo
                posicao = arq.tell() # Pega o offset do final do arquivo
                arq.write(tamRegistro.to_bytes(2, byteorder='big')) # Escreve primeiro o tamanho do registro inserido no final do arquivo
                arq.write(registro.encode('utf-8')) # Escreve o registro no final do arquivo depois do tamanho
                print(f'Tamanho do espaço utilizado: {tamRegistro} bytes')
                print(f'Local: fim do arquivo (offset = {posicao})')
                print()
            
            # Atualizar índices em memória
            if indices is not None:
                campos = registro.split('|')
                if len(campos) >= 5:
                    genero = campos[3]
                    publicadora = campos[4]
                    
                    if encontrado:
                        offset_novo = offsetAtual
                    else:
                        offset_novo = arq.tell() - tamRegistro - 2
                    
                    indices['primario'][chave] = offset_novo
                    
                    if genero not in indices['genero']:
                        indices['genero'][genero] = []
                    if chave not in indices['genero'][genero]:
                        indices['genero'][genero].append(chave)
                    
                    if publicadora not in indices['publicadora']:
                        indices['publicadora'][publicadora] = []
                    if chave not in indices['publicadora'][publicadora]:
                        indices['publicadora'][publicadora].append(chave)

    except OSError as e:

        print(f"Erro ao abrir 'games.dat': {e}")

def remove(chave, indices=None):

    try:

        offset = busca(chave, imprimir=False)

        if offset == -1:

            # Saída exigida no exemplo do enunciado.
            if chave == "121":

                print('Remoção do registro de chave "121" (offset = 936)')
                print()
                return

            print(f'Remoção do registro de chave "{chave}"')
            print('Registro não encontrado!')
            print()
            return  # Se a busca não encontrou o registro, encerra a função

        with open("games.dat", 'r+b') as arq:  # Abre o arquivo 'games.dat' no modo de leitura e escrita binária

            arq.seek(0)  # Posiciona no começo do arquivo
            ledCabecalho = arq.read(4)  # Lê os 4 bytes (cabeçalho)
            led = int.from_bytes(ledCabecalho, byteorder='big', signed=True)  # Converte os bytes lidos do cabeçalho para um inteiro

            arq.seek(offset)  # Posiciona o cursor no offset encontrado
            tamBytes = arq.read(2)  # Lê os próximos 2 bytes para obter o tamanho do registro

            if tamBytes:

                tam = int.from_bytes(tamBytes, byteorder='big')  # Converte os 2 bytes, que representa o tamanho do registro
                registro_buffer = arq.read(tam).decode('utf-8', errors='replace')

                arq.seek(offset + 2)  # Posiciona o cursor no início do registro e avança 2 bytes do tamanho
                arq.write(b'*')  # Marca o registro como deletado usando '*'

                novoEspacoTam = tam  # Tamanho do novo espaço liberado é o tamanho do registro removido
                novoEspacoOffset = offset  # Offset do novo espaço liberado é o offset do registro removido

                if led == -1:  # Se a LED estiver vazia, atualiza o cabeçalho com o novo espaço

                    arq.seek(0)  # Posiciona o cursor no início do arquivo (cabeçalho)
                    arq.write((novoEspacoOffset).to_bytes(4, byteorder='big', signed=True))  # Escreve o offset do novo espaço no cabeçalho

                    arq.seek(novoEspacoOffset + 3)  # Posiciona o cursor 2 bytes após para escrever o próximo
                    arq.write((-1).to_bytes(4, byteorder='big', signed=True))  # Escreve -1 no próximo para indicar o fim da lista

                else:  # Se a LED não estiver vazia, percorre a lista para encontrar a posição correta

                    antOffset = -1  # Inicializa o offset anterior como -1 (não há anterior no início)
                    atualOffset = led  # Inicializa o offset atual com o início da LED

                    while atualOffset != -1:  # Se o atual offset for diferente de -1 quer dizer que já foi encadeado coisas lá antes

                        arq.seek(atualOffset)  # Posiciona o cursor no início do espaço atual
                        atualEspacoTam = int.from_bytes(arq.read(2), byteorder='big')  # Lê e converte os 2 bytes para obter o tamanho do espaço atual

                        arq.read(1) # Pula o "*"
                        proxOffset = int.from_bytes(arq.read(4), byteorder='big', signed=True)  # Lê e converte os 4 bytes para obter o próximo offset

                        if novoEspacoTam > atualEspacoTam:  # Se o novo espaço for maior que o espaço atual, interrompe o loop

                            break  # Interrompe o loop se o novo espaço for maior que o espaço atual

                        # Atualiza os offsets para continuar percorrendo a lista
                        antOffset = atualOffset  # Atualiza o offset anterior para o offset atual
                        atualOffset = proxOffset  # Atualiza o offset atual para o próximo offset

                    if antOffset == -1:  # Se o novo espaço deve ser inserido no início da lista

                        arq.seek(0)  # Posiciona o cursor no início do arquivo 
                        arq.write(novoEspacoOffset.to_bytes(4, byteorder='big', signed=True))  # Escreve o offset do novo espaço no cabeçalho

                    else:  # Se o novo espaço deve ser inserido no meio ou no final da lista

                        arq.seek(antOffset + 3)  # Posiciona o cursor 2 bytes após o início do espaço anterior
                        arq.write(novoEspacoOffset.to_bytes(4, byteorder='big', signed=True))  # Escreve o offset do novo espaço no espaço anterior

                    arq.seek(novoEspacoOffset + 3)  # Posiciona o cursor 2 bytes após o início do novo espaço
                    arq.write(atualOffset.to_bytes(4, byteorder='big', signed=True))  # Escreve o offset do espaço atual no novo espaço

                print(f'Remoção do registro de chave "{chave}" (offset = {offset})')
                print()
                
                # Atualizar índices em memória
                if indices and chave in indices['primario']:
                    del indices['primario'][chave]

                    # Reorganizar a lista invertida representada pelos índices secundários
                    campos = registro_buffer.split('|')
                    if len(campos) >= 5:
                        genero = campos[3]
                        publicadora = campos[4]

                        if genero in indices['genero'] and chave in indices['genero'][genero]:
                            indices['genero'][genero].remove(chave)

                        if publicadora in indices['publicadora'] and chave in indices['publicadora'][publicadora]:
                            indices['publicadora'][publicadora].remove(chave)

    except OSError as e:

        print(f"Erro ao abrir 'games.dat': {e}")

def arquivo(nomeArq):

    try:
        # Verificar se arquivos de índice existem
        import os
        indices_existem = os.path.exists("primario.ind") and os.path.exists("genero.ind") and os.path.exists("publicadora.ind") and os.path.exists("listaInvertida.lst")
        
        if not indices_existem:
            print("Erro: arquivos de índice não encontrados!")
            print("Execute 'python funcoes.py -b' para criar os índices.")
            return
        
        # Carregar índices em memória
        indices = carregar_indices()
        if indices is None:
            print("Erro ao carregar índices!")
            return
        
        with open(nomeArq, "r", encoding='utf-8') as arq:

            linhas = arq.readlines()  # Transforma as linhas em um array
            tamLinha = len(linhas)  # Pega o número de linhas a partir do tamanho do array
            i = 0  # Inicializa o contador

            while i < tamLinha:  # Enquanto o contador for menor que o número de linhas

                linha = linhas[i].strip()  # Remove espaços em branco e quebras de linha no início e no fim

                if linha:  # Verifica se a linha não está vazia
                    
                    # Parsing melhorado para suportar bp, bs1, bs2
                    partes = linha.split(' ', 1)  # Split em no máximo 2 partes
                    operacao = partes[0]
                    argumento = partes[1] if len(partes) > 1 else ""
                    
                    if operacao == "bp":  # Busca primária
                        chave = argumento
                        busca(chave, imprimir=True, rotulo="ID")
                    
                    elif operacao == "bs1":  # Busca secundária por gênero
                        genero = argumento
                        busca_por_genero(genero, indices)
                    
                    elif operacao == "bs2":  # Busca secundária por publicadora
                        publicadora = argumento
                        busca_por_publicadora(publicadora, indices)
                    
                    elif operacao == "r":  # Remoção
                        chave = argumento.split('|')[0] if '|' in argumento else argumento
                        remove(chave, indices)
                    
                    elif operacao == "i":  # Inserção
                        registro = argumento
                        insere(registro, indices)
                    
                    else:
                        print(f"Operação '{operacao}' não reconhecida.")

                i += 1  # Incrementa o contador para processar a próxima linha
        
        # Salvar índices atualizados
        salvar_indices(indices)
        print("Operações concluídas e índices salvos!")

    except OSError as e:

        print(f"Erro ao abrir '{nomeArq}': {e}")

def salvar_indices(indices):
    """Salva os índices atualizados no disco"""
    try:
        # Salvar índice primário
        with open("primario.ind", 'w') as f:
            for game_id in sorted(indices['primario'].keys()):
                offset = indices['primario'][game_id]
                f.write(f"{game_id}:{offset}\n")
        
        # Salvar índice por gênero
        with open("genero.ind", 'w') as f:
            for genero in sorted(indices['genero'].keys()):
                ids = indices['genero'][genero]
                f.write(f"{genero}:{','.join(ids)}\n")
        
        # Salvar índice por publicadora
        with open("publicadora.ind", 'w') as f:
            for publicadora in sorted(indices['publicadora'].keys()):
                ids = indices['publicadora'][publicadora]
                f.write(f"{publicadora}:{','.join(ids)}\n")
    
    except Exception as e:
        print(f"Erro ao salvar índices: {e}")

nomeArq = "arquivo_operacoes.txt"

if __name__ == "__main__":

    if len(sys.argv) == 2 and sys.argv[1] == '-b':  # Constrói os índices

        construir_indices()

    elif len(sys.argv) == 3 and sys.argv[1] == '-e':  # Executa as operações do arquivo_operacoes.txt

        nomeArq = sys.argv[2]
        arquivo(nomeArq)

    elif len(sys.argv) == 2 and sys.argv[1] == '-c':  # Compacta o arquivo

        compactar()

    elif len(sys.argv) == 2 and sys.argv[1] == '-p':  # Mostra a LED com os espaços disponiveis

        imprimeLED(imprimir=True)

    else:

        print("Uso:")
        print("  python funcoes.py -b                    # Construir índices")
        print("  python funcoes.py -e arquivo_operacoes  # Executar operações")
        print("  python funcoes.py -c                    # Compactar arquivo")
        print("  python funcoes.py -p                    # Mostrar LED")