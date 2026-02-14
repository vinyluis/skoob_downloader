"""CLI entry point for the Skoob downloader."""
import asyncio
from enum import Enum
from typing import Annotated

import typer

from skoob_downloader.downloader import run_download

app = typer.Typer(
  name='skoob-downloader',
  help='Baixe sua biblioteca do Skoob e exporte para Goodreads/StoryGraph.',
)


class ExportFormat(str, Enum):
  """Available export formats."""
  GOODREADS = 'goodreads'
  JSON = 'json'
  ALL = 'all'


@app.command()
def download(
  token: Annotated[str, typer.Option(
    '--token', '-t',
    help='Token JWT do Skoob (cookie "tokenClient" do navegador).',
    prompt='Cole seu token JWT do Skoob',
  )],
  user_id: Annotated[str | None, typer.Option(
    '--user-id', '-u',
    help='ID do usuário Skoob (detectado automaticamente do token se omitido).',
  )] = None,
  output: Annotated[str, typer.Option(
    '--output', '-o',
    help='Nome base dos arquivos (CSV: {output}_export.csv, JSON: {output}_backup.json).',
  )] = 'skoob',
  fmt: Annotated[ExportFormat, typer.Option(
    '--format', '-f',
    help='Formato de exportação.',
  )] = ExportFormat.ALL,
  skip_details: Annotated[bool, typer.Option(
    '--skip-details',
    help=(
      'Pular busca de detalhes individuais dos livros. '
      'ATENÇÃO: sem isso, o ISBN não será coletado e o '
      'matching no Goodreads/StoryGraph será impreciso.'
    ),
  )] = False,
  no_tags: Annotated[bool, typer.Option(
    '--no-tags',
    help='Não incluir gêneros e labels na coluna Bookshelves do CSV.',
  )] = False,
  split_shelves: Annotated[bool, typer.Option(
    '--split-shelves',
    help='Adicionar tipo do item (books/manga/comics) na coluna Bookshelves.',
  )] = False,
  delay: Annotated[float, typer.Option(
    '--delay', '-d',
    help='Delay entre requisições à API em segundos.',
  )] = 0.5,
) -> None:
  """Baixa todos os livros da sua estante do Skoob e exporta."""
  if skip_details:
    typer.echo(
      'AVISO: --skip-details ativado. ISBNs e gêneros NÃO serão coletados. '
      'O matching no Goodreads/StoryGraph pode falhar para alguns livros.',
    )
  asyncio.run(run_download(
    token=token,
    user_id=user_id,
    output=output,
    fmt=fmt.value,
    include_details=not skip_details,
    include_tags=not no_tags,
    split_shelves=split_shelves,
    delay=delay,
  ))


if __name__ == '__main__':
  app()
