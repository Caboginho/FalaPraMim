import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/service_scheduling.dart';

class ServiceHoursScreen extends StatefulWidget {
  const ServiceHoursScreen({super.key});

  @override
  State<ServiceHoursScreen> createState() => _ServiceHoursScreenState();
}

class _ServiceHoursScreenState extends State<ServiceHoursScreen> {
  static const _dayNames = [
    'Segunda-feira',
    'Terça-feira',
    'Quarta-feira',
    'Quinta-feira',
    'Sexta-feira',
    'Sábado',
    'Domingo',
  ];

  final Map<int, _EditableDay> _days = {
    for (var weekday = 0; weekday < 7; weekday++) weekday: _EditableDay(),
  };
  bool _loading = true;
  bool _saving = false;
  bool _started = false;
  String? _error;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_started) {
      _started = true;
      _load();
    }
  }

  Future<void> _load() async {
    final state = context.read<AppState>();
    final businessId = state.activeBusinessId;
    if (businessId == null) {
      setState(() {
        _loading = false;
        _error = 'Selecione ou cadastre um negócio para configurar a agenda.';
      });
      return;
    }
    try {
      final rules = await state.businessRepository.getServiceHours(businessId);
      if (!mounted) return;
      setState(() {
        for (final rule in rules) {
          _days[rule.weekday] = _EditableDay(
            isOpen: true,
            opensMinute: rule.opensMinute,
            closesMinute: rule.closesMinute,
          );
        }
        _loading = false;
        _error = null;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = error.message;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loading = false;
        _error = 'Não foi possível carregar os horários do negócio.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final business = context.watch<AppState>().activeBusiness;
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(_error!, textAlign: TextAlign.center),
        ),
      );
    }
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          'Horários para serviços',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        Text(
          'As reservas usam o fuso ${business?.timezone ?? 'do negócio'}. '
          'Cada horário ocupado bloqueia a capacidade do negócio.',
        ),
        const SizedBox(height: 12),
        for (var weekday = 0; weekday < 7; weekday++) _buildDayCard(weekday),
        const SizedBox(height: 12),
        PrimaryButton(
          onPressed: _saving ? null : _save,
          label: _saving ? 'Salvando…' : 'Salvar agenda semanal',
          fullWidth: true,
        ),
        const SizedBox(height: 12),
        const Text(
          'O MVP permite um período de atendimento por dia e uma reserva '
          'por negócio em cada intervalo. Intervalos de 15 minutos.',
          style: TextStyle(color: Colors.black54),
        ),
      ],
    );
  }

  Widget _buildDayCard(int weekday) {
    final day = _days[weekday]!;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(
          children: [
            SwitchListTile(
              contentPadding: const EdgeInsets.symmetric(horizontal: 8),
              title: Text(_dayNames[weekday]),
              subtitle: Text(
                day.isOpen ? 'Aberto para agendamentos' : 'Fechado',
              ),
              value: day.isOpen,
              onChanged: (value) => setState(() => day.isOpen = value),
            ),
            if (day.isOpen)
              Row(
                children: [
                  Expanded(
                    child: TextButton.icon(
                      onPressed: () => _chooseTime(weekday, opening: true),
                      icon: const Icon(Icons.login),
                      label: Text(
                        'Abre ${_formatMinute(context, day.opensMinute)}',
                      ),
                    ),
                  ),
                  Expanded(
                    child: TextButton.icon(
                      onPressed: () => _chooseTime(weekday, opening: false),
                      icon: const Icon(Icons.logout),
                      label: Text(
                        'Fecha ${_formatMinute(context, day.closesMinute)}',
                      ),
                    ),
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _chooseTime(int weekday, {required bool opening}) async {
    final day = _days[weekday]!;
    final initial = opening ? day.opensMinute : day.closesMinute;
    final selected = await showTimePicker(
      context: context,
      initialTime: TimeOfDay(
        hour: initial >= 1440 ? 23 : initial ~/ 60,
        minute: initial >= 1440 ? 45 : initial % 60,
      ),
      helpText: 'Escolha em intervalos de 15 minutos',
    );
    if (selected == null || !mounted) return;
    final minute = selected.hour * 60 + selected.minute;
    if (minute % 15 != 0) {
      showMessage(context, 'Escolha minutos 00, 15, 30 ou 45.');
      return;
    }
    setState(() {
      if (opening) {
        day.opensMinute = minute;
      } else {
        day.closesMinute = minute;
      }
    });
  }

  Future<void> _save() async {
    final state = context.read<AppState>();
    final businessId = state.activeBusinessId;
    if (businessId == null) return;
    final activeDays = <ServiceHoursRule>[];
    for (var weekday = 0; weekday < 7; weekday++) {
      final day = _days[weekday]!;
      if (!day.isOpen) continue;
      if (day.opensMinute >= day.closesMinute) {
        showMessage(
          context,
          'Em ${_dayNames[weekday]}, o fechamento deve ser após a abertura.',
        );
        return;
      }
      activeDays.add(
        ServiceHoursRule(
          weekday: weekday,
          opensMinute: day.opensMinute,
          closesMinute: day.closesMinute,
        ),
      );
    }
    setState(() => _saving = true);
    try {
      await state.businessRepository.replaceServiceHours(
        businessId: businessId,
        days: activeDays,
      );
      if (!mounted) return;
      showMessage(context, 'Agenda semanal salva.');
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) showMessage(context, 'Não foi possível salvar a agenda.');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  String _formatMinute(BuildContext context, int minute) {
    if (minute >= 1440) return '24:00';
    final time = TimeOfDay(hour: minute ~/ 60, minute: minute % 60);
    return time.format(context);
  }
}

class _EditableDay {
  _EditableDay({
    this.isOpen = false,
    this.opensMinute = 540,
    this.closesMinute = 1020,
  });

  bool isOpen;
  int opensMinute;
  int closesMinute;
}
