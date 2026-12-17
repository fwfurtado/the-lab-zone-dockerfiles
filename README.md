# the-lab-zone-dockerfiles

Colecao de imagens Docker usadas no ecossistema The Lab Zone.

## Imagens

- [`asterisk`](asterisk/README.md)
- `dbt-runner`
- `goose-runner`
- [`home-assistant`](home-assistant/README.md)
- `lightrag-langfuse`
- `mcp-server-qdrant`
- `qa-indexer`
- [`kubelet-csr-approver`](kubelet-csr-approver/README.md)
- [`reloader`](reloader/README.md)

## Labels OCI

Todos os `Dockerfile` definem:

- `org.opencontainers.image.title`
- `org.opencontainers.image.authors`
- `org.opencontainers.image.vendor`
- `org.opencontainers.image.licenses`

O workflow em [`.github/workflows/publish.yaml`](.github/workflows/publish.yaml) adiciona no build:

- `org.opencontainers.image.source`
- `org.opencontainers.image.version`
- `org.opencontainers.image.revision`

## Publicacao

As imagens sao publicadas no GitHub Container Registry via GitHub Actions em pushes para a branch `main` quando ha alteracoes nas pastas das imagens.

## CI e catálogo

O catálogo [`.github/images.json`](.github/images.json) é a fonte única
das imagens. Para adicionar uma imagem, criar o diretório com Dockerfile
e registrar o nome no catálogo. Os campos no_cache_filters e security_scan
controlam o cache de estágios e o scan final no CI de PR.

A Composite Action detect-images usa o mesmo script nos dois workflows.
validate.yaml executa em PRs com permissões de leitura, sem login, tags
de release ou push. publish.yaml continua publicando via SemVer em main
ou disparo manual em main. Push usa before/sha; PR usa merge-base.
Mudanças compartilhadas em .github validam todas as imagens em PR,
mas não publicam imagens não alteradas em main. Alterações apenas no
catálogo de uma imagem existente exigem disparo manual se for necessário
republicá-la. O disparo manual vazio seleciona todas; nome desconhecido
falha. Não há filtros de paths duplicando o catálogo.

Testar seleção localmente (bash, git, jq):

    bash .github/actions/detect-images/test-detect-changes.sh

Opcionalmente cada imagem pode fornecer validate-image.sh, que recebe
a tag local construída para verificar seu contrato de runtime.
