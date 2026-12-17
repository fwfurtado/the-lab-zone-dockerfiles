# Asterisk — música de espera

Imagem derivada da mesma versão/digest `docker.io/andrius/asterisk:22.12.0_debian-trixie` usada no GitOps. Adiciona uma faixa à classe `[default]` de `musiconhold.conf`, remove o `users.conf` de exemplo herdado da imagem base e define `br` como país padrão em `indications.conf`; não altera o binário nem os módulos do Asterisk. O Pod copia `/var/lib/asterisk` da imagem para `emptyDir` pelo initContainer `stage-runtime`, portanto os arquivos sobrevivem a reinícios e atualizações do Pod sem um PVC para música.

O `users.conf` da imagem base tem apenas `[general]`, sem ramais ativos, e causa aviso de depreciação no `pbx_config`. Os ramais usados no Prod são definidos em `pjsip.conf`; manter `pbx_config` carregado e `res_phoneprov` excluído no `modules.conf` do Deployment.

`indications.conf` mantém todos os perfis herdados da imagem; apenas `[general] country=us` passa a `country=br`. Isso afeta tons gerados pelo Asterisk, não tons gerados localmente por softphones ou pelo HT813. Após o rollout, `asterisk -rx "indication show"` deve indicar `Default tone zone: br`; o aviso informativo de país padrão passa a mencionar `br`.

O arquivo `ai-generated-music-on-hold.wav` foi criado pelo operador com ElevenLabs (PCM 16-bit estéreo, 48 kHz, 135 s). Os dois arquivos G.711 têm 8 kHz, mono, 135 s e 1.080.000 bytes cada. O WAV original fica no repositório para preservar a fonte; `.dockerignore` impede copiá-lo para a imagem. Não reutilizar ou redistribuir o áudio como música livre: trata-se de uma obra gerada pelo operador; conferir as condições da conta ElevenLabs antes de outra forma de distribuição.

Para reproduzir a conversão com FFmpeg:

```sh
ffmpeg -i ai-generated-music-on-hold.wav -map 0:a:0 -vn -ac 1 -ar 8000 -c:a pcm_alaw -f alaw ai-generated-music-on-hold.alaw
ffmpeg -i ai-generated-music-on-hold.wav -map 0:a:0 -vn -ac 1 -ar 8000 -c:a pcm_mulaw -f mulaw ai-generated-music-on-hold.ulaw
```

Após publicar a imagem em GHCR, atualizar **os dois** contêineres (`stage-runtime` e `asterisk`) em `clusters/prod/asterisk/deployment.yaml` para o **mesmo digest** publicado. Não apontar o Deployment para a tag móvel `latest`. Conferir `moh show classes` e o áudio real ao colocar uma chamada em espera; os arquivos são de mídia, não configurações do ConfigMap.
