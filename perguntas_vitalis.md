# Vitalis — Perguntas para levantamento de requisitos

**Objetivo:** esclarecer informações ainda não respondidas pelo material do teste técnico, antes de definir arquitetura, prioridades e fases de entrega.

As perguntas estão ordenadas por prioridade. 

### Prioridade alta

1. **Composição das glosas:** Como se distribuem os aproximadamente R$ 60 mil mensais em glosas entre exames realizados sem autorização, repetições fora do prazo permitido e eventuais outras causas? Existem outros fatores que corroboram esse valor?

   **Por que importa:** verificar se as regras de validação previstas atacam todas as causas relevantes das perdas financeiras ou se existem outras situações a prevenir.

2. **Processos das operadoras menores:** Como funciona atualmente o processo de autorização nas operadoras menores? Há etapas ou procedimentos comuns entre elas que poderiam ser automatizados mesmo sem integração direta com cada sistema?

   **Por que importa:** identificar oportunidades de criar um fluxo central reutilizável, com adaptações específicas por operadora, sem depender da automação integral de todos os portais.

3. **Critérios para revisão humana:** Quais critérios o laboratório utiliza para determinar que um pedido médico necessita de revisão humana? Existem situações em que a conferência é obrigatória, mesmo quando a IA não identifica divergências?

   **Por que importa:** estabelecer limites seguros para a automação e definir quando uma solicitação deve ser encaminhada aos atendentes.

4. **Possibilidade de agendamento parcial:** Quando uma solicitação contém vários exames e apenas alguns estão liberados, o laboratório permite agendar os exames liberados enquanto os demais aguardam autorização?

   **Por que importa:** definir o fluxo operacional futuro e avaliar se será necessário controlar liberações e agendamentos individuais por exame. No código mínimo do teste, será respeitada a regra R10: a solicitação inteira só fica pronta quando todos os exames estão liberados ou autorizados.

### Prioridade média

5. **Origem dos atrasos nas autorizações:** Os atrasos nas autorizações estão concentrados em determinados exames ou convênios? Quanto do tempo de espera se deve à análise da operadora e quanto às etapas manuais executadas pelos atendentes?

   **Por que importa:** separar atrasos que a automação pode reduzir daqueles que dependem de decisões externas.

6. **Alternativas para o AgendaFácil:** Existe alguma possibilidade de integração com o AgendaFácil já discutida com o fornecedor? Como funciona atualmente a consulta de horários disponíveis, o envio das opções ao paciente e a confirmação do horário escolhido?

   **Por que importa:** Compreender o fluxo completo de agendamento e avaliar as possibilidades de integração com o AgendaFácil, identificando como são consultados os horários, como o paciente realiza sua escolha e como a disponibilidade é verificada antes da confirmação, evitando conflitos de agendamento.

7. **Pagamento no atendimento particular:** Como funciona atualmente o pagamento dos exames particulares? Ele precisa ser confirmado antes do agendamento ou pode ser realizado no dia do exame?

   **Por que importa:** esclarecer se a automação do atendimento particular exigirá alguma verificação de pagamento ou integração financeira. O teste já determina o cálculo do preço e a dispensa de autorização para particulares.

### Prioridade complementar

8. **Gargalos dentro do atendimento:** Quais etapas do atendimento consomem mais tempo dos atendentes — leitura do pedido, conferência das regras, solicitação de autorização, consulta de horários ou comunicação com o paciente? O laboratório possui alguma medição desses tempos?

   **Por que importa:** orientar a priorização por etapa, em vez de repetir os números de volume por canal e tempo médio no WhatsApp já informados pelo cliente.

9. **Tratamento de pedidos ilegíveis ou ambíguos:** Como a equipe procede atualmente quando recebe pedidos médicos ilegíveis, incompletos ou com informações ambíguas? Existe um procedimento padronizado para solicitar esclarecimentos?

   **Por que importa:** definir situações de exceção e os pontos em que a identificação automática deve interromper o fluxo e solicitar revisão ou nova informação.