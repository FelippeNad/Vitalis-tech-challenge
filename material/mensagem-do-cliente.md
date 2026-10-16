# Mensagem do cliente

> Empresa, pessoas, operadoras e sistemas fictícios. Os números abaixo foram informados pelo cliente e ninguém mediu.

**De:** Marcelo Tavares, Diretor de Operações do Laboratório Vitalis
**Para:** Bluelephant
**Assunto:** Projeto de atendimento automático

Olá, pessoal.

Obrigado pela conversa de ontem. Como combinado, segue o contexto por escrito.

## Quem somos

O Vitalis é um laboratório de análises clínicas e imagem com 4 unidades: três em Curitiba (Centro, Batel e Portão) e uma em São José dos Pinhais. Nem toda unidade faz todo exame: coleta de laboratório tem em todas, mas tomografia e ressonância só no Centro, e ultrassom só no Centro, no Batel e em São José.

## Como funciona hoje

Recebemos umas 9 mil solicitações de exame por mês. Uns 70% chegam pelo WhatsApp, o resto pelo telefone e pelo site. O paciente manda a foto do pedido médico e o nosso time de 11 atendentes faz o resto:

1. Lê o pedido (muitas vezes escrito à mão) e identifica os exames.
2. Confere o convênio. Duas operadoras somam a maior parte do volume:
   - **SaúdeMais**: tem um portal e, segundo eles, uma API. A gente nunca usou a API. Os atendentes fazem tudo no portal.
   - **VivaCoop**: só tem portal, com captcha. Não tem API.
   - Também atendemos particular e outras operadoras menores.
3. Para os exames que precisam de autorização prévia, pede autorização à operadora. A resposta pode levar de minutos a dias. Enquanto isso, o paciente fica esperando e pergunta várias vezes no WhatsApp.
4. Quando sai a autorização, procura um horário na agenda da unidade e marca. A agenda é o sistema **AgendaFácil**, que não tem API. Hoje é tudo manual na tela.
5. Manda para o paciente as orientações de preparo (jejum etc.) e a unidade.

As regras de cada operadora (o que precisa de autorização, de quanto em quanto tempo pode repetir um exame, idade mínima) ficam numa planilha que a supervisora atualiza quando a operadora avisa. A lista de que exame cada unidade faz fica em outra planilha.

O sistema do laboratório (LabSys) guarda o histórico de exames de cada paciente e tem uma API REST, que hoje só usamos para mandar resultado ao site.

## O problema

- **Demora.** O tempo médio para responder um paciente no WhatsApp está em umas 5 horas. Segunda de manhã fica pior. Muita gente desiste e vai para o concorrente.
- **Glosa.** Perdemos uns R$ 60 mil por mês com exame feito e não pago pela operadora. Pelo que o faturamento me disse, a maioria é exame repetido antes do prazo permitido e exame feito sem autorização.
- **Atendentes sobrecarregados.** Rotatividade alta e treinamento demorado, porque as regras de cada operadora são muitas.

## O que eu quero

Um agente de IA no WhatsApp que atenda 24 horas: lê a foto do pedido, pede a autorização, marca na agenda e manda as orientações, sem atendente. Os atendentes ficariam só para os casos difíceis.

## Restrições

- Nossa encarregada de dados (LGPD) já avisou que pedido médico é dado de saúde e quer saber para onde essas imagens vão.
- Em janeiro começa um contrato novo com a SaúdeMais, que deve aumentar o volume.
- Orçamento a gente conversa, mas preciso de uma proposta com prazo, custo e o que vem em cada fase para levar para a diretoria.

Em anexo seguem a documentação da API da SaúdeMais, as nossas planilhas (exames, unidades, regras das operadoras), um extrato do histórico de exames e algumas solicitações da semana passada, já transcritas.

Abraço,
Marcelo
