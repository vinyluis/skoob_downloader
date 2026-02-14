# Skoob Downloader

Ferramenta para baixar sua biblioteca do Skoob e exportar nos formatos compatíveis com **Goodreads** e **StoryGraph**.

## O que é exportado?

- Título, autor, editora, ano, páginas
- Status de leitura (lido, lendo, quero ler, abandonei, relendo)
- Nota/avaliação
- Data de conclusão da leitura
- Data de adição à estante
- **ISBN-13** (essencial para matching no Goodreads/StoryGraph)
- Gêneros
- Tags (favorito, tenho, emprestei, desejado)

## Formatos de saída

| Formato | Arquivo | Uso |
|---------|---------|-----|
| Goodreads CSV | `skoob_export.csv` | Importar no Goodreads e StoryGraph |
| JSON | `skoob_backup.json` | Backup completo dos dados do Skoob |

## Instalação

```bash
pip install httpx pydantic typer
```

## Como obter o token JWT

O Skoob usa autenticação via JWT. Para obter seu token:

1. Abra o navegador e acesse [skoob.com.br](https://www.skoob.com.br)
2. Faça login na sua conta
3. Abra as **Ferramentas do Desenvolvedor** (F12 ou Ctrl+Shift+I)
4. Vá na aba **Application** (Chrome) ou **Storage** (Firefox)
5. No menu lateral, clique em **Cookies** → `https://www.skoob.com.br`
6. Procure o cookie chamado **`tokenClient`**
7. Copie o **valor** inteiro do cookie (começa com `eyJ...`)

> O token expira em aproximadamente 15 dias. Se der erro de autenticação, repita o processo.

## Uso

### Comando básico (exporta CSV + JSON)

```bash
python -m skoob_downloader.cli download --token SEU_TOKEN_AQUI
```

### Exportar apenas CSV para Goodreads/StoryGraph

```bash
python -m skoob_downloader.cli download --token SEU_TOKEN -f goodreads -o minha_estante
```

### Exportar apenas JSON

```bash
python -m skoob_downloader.cli download --token SEU_TOKEN -f json
```

### Exportar sem tags (gêneros/labels) na coluna Bookshelves

```bash
python -m skoob_downloader.cli download --token SEU_TOKEN --no-tags
```

### Exportar com categorias (books/manga/comics) nos shelves

```bash
python -m skoob_downloader.cli download --token SEU_TOKEN --split-shelves
```

### Categorias sem tags granulares (recomendado para import limpo)

```bash
python -m skoob_downloader.cli download --token SEU_TOKEN --no-tags --split-shelves
```

### Todas as opções

```
Opções:
  --token, -t       Token JWT do Skoob (obrigatório)
  --user-id, -u     ID do usuário (detectado automaticamente do token)
  --output, -o      Nome base dos arquivos (padrão: skoob → skoob_export.csv + skoob_backup.json)
  --format, -f      Formato: goodreads, json, all (padrão: all)
  --skip-details    Pular busca de detalhes (mais rápido, mas SEM ISBN)
  --no-tags         Não incluir gêneros e labels na coluna Bookshelves
  --split-shelves   Adicionar categoria (books/manga/comics) nos Bookshelves
  --delay, -d       Delay entre requisições em segundos (padrão: 0.5)
```

## Importando no Goodreads

1. Acesse [goodreads.com/review/import](https://www.goodreads.com/review/import)
2. Clique em **Browse** e selecione o arquivo `skoob_export.csv`
3. Clique em **Import**

## Importando no StoryGraph

1. Acesse [thestorygraph.com](https://app.thestorygraph.com)
2. Vá em **Manage Account** → **Import/Export**
3. Selecione **Import from Goodreads**
4. Faça upload do arquivo `skoob_export.csv`

## Testes

```bash
pip install pytest pytest-asyncio respx
pytest tests/ -v
```
