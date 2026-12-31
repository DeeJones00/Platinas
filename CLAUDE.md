# Platinas

App pessoal (PWA sem build, GitHub Pages) para usar no iPhone enquanto joga: guia de bolso para riscar itens; a Vitrine é complementar. Conversa e textos em português do Brasil.

## Jogo novo: perguntar antes de criar

Quando o usuário só disser o nome de um jogo, **pergunte primeiro o que criar** (guia de troféus até a platina, mapa, checklist de 100%, colecionáveis, algo mais?) e só depois cadastre tudo sobre ele. Se o pedido já disser o que ele quer, não pergunte de novo.

- Ele joga **sempre no PS5**: use de preferência guias de PS5 (lista de troféus da PSN, com platina e graus). Fontes de PC só para completar; avise quando algo só vale para o PC.
- Um guia separado por jogo, com nomes dos troféus em português quando houver localização oficial.
- Nunca misture os jogos: o mapa de um jogo abre só pela tela dele.
- Fontes: texto escrito com palavras próprias e crédito no guia. Não copie mapas nem bancos de dados de sites que bloqueiam acesso automático ou não permitem reuso (MapGenie, por exemplo).

## Regras do app

- Nunca perder progresso: ids de guias, itens e locais não mudam. O progresso sincroniza com o servidor (`servidor/`); testes automáticos devem bloquear `*.workers.dev`.
- Sem botões de gerenciamento, importar ou backup. O usuário pede mudanças pelo chat.
- A ordem e a seção dos jogos ele muda no app, segurando e arrastando (`arr` em `app.js`). Essa escolha vale mais que as listas `FINALIZADOS` e `ABANDONADOS`: se ele pedir pelo chat para mudar um jogo de seção, lembre que o app pode já ter uma escolha salva.
- A cada publicação, aumente a versão do cache em `sw.js` e inclua ali os arquivos novos de dados.
