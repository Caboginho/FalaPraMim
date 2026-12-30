import 'dart:async';

import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/delivery.dart';

class CourierDeliveriesScreen extends StatefulWidget {
  const CourierDeliveriesScreen({super.key});

  @override
  State<CourierDeliveriesScreen> createState() =>
      _CourierDeliveriesScreenState();
}

class _CourierDeliveriesScreenState extends State<CourierDeliveriesScreen>
    with WidgetsBindingObserver {
  Future<List<Delivery>>? _future;
  final Set<String> _busyDeliveries = {};
  Timer? _gpsTimer;
  String? _trackingDeliveryId;
  bool _sendingGps = false;
  bool _trackingErrorShown = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _gpsTimer?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed && _trackingDeliveryId != null) {
      _stopTracking();
    }
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadDeliveries();
  }

  Future<List<Delivery>> _loadDeliveries() async {
    final state = context.read<AppState>();
    final assigned = await state.orderRepository.getMyDeliveries();
    final courierBusinesses = state.businesses.where(
      (business) => business.isActive && business.memberRole == 'courier',
    );
    final availableGroups = await Future.wait(
      courierBusinesses.map(
        (business) => state.orderRepository.getAvailableDeliveries(business.id),
      ),
    );
    final combined = [...assigned, ...availableGroups.expand((group) => group)];
    final unique = <String, Delivery>{
      for (final delivery in combined) delivery.id: delivery,
    };
    return unique.values.toList();
  }

  Future<void> _refresh() async {
    final future = _loadDeliveries();
    setState(() => _future = future);
    await future;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Minhas entregas'),
        actions: [
          IconButton(onPressed: _refresh, icon: const Icon(Icons.refresh)),
        ],
      ),
      body: FutureBuilder<List<Delivery>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final message = snapshot.error is ApiException
                ? (snapshot.error as ApiException).message
                : 'Não foi possível carregar as entregas.';
            return Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(message, textAlign: TextAlign.center),
                  TextButton(
                    onPressed: _refresh,
                    child: const Text('Tentar novamente'),
                  ),
                ],
              ),
            );
          }
          final deliveries = snapshot.data ?? const <Delivery>[];
          if (deliveries.isEmpty) {
            return const Center(
              child: Padding(
                padding: EdgeInsets.all(24),
                child: Text(
                  'Nenhuma corrida disponível ou atribuída no momento. Atualize para consultar novas entregas.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }
          return RefreshIndicator(
            onRefresh: _refresh,
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: deliveries.length,
              itemBuilder: (context, index) =>
                  _buildDeliveryCard(deliveries[index]),
            ),
          );
        },
      ),
    );
  }

  Widget _buildDeliveryCard(Delivery delivery) {
    final isBusy = _busyDeliveries.contains(delivery.id);
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              delivery.businessName ?? 'Entrega FalaPraMim!',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 4),
            Text(
              'Pedido #${delivery.orderId.substring(0, 6)} · ${_statusLabel(delivery.status)}',
            ),
            if (delivery.distanceKm != null || delivery.etaMinutes != null) ...[
              const SizedBox(height: 6),
              Text(
                [
                  if (delivery.distanceKm != null)
                    '${delivery.distanceKm!.toStringAsFixed(1)} km',
                  if (delivery.etaMinutes != null)
                    'estimativa ${delivery.etaMinutes} min',
                ].join(' · '),
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
            if (delivery.shippingAddress != null) ...[
              const SizedBox(height: 8),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.location_on_outlined, size: 20),
                  const SizedBox(width: 8),
                  Expanded(child: Text(delivery.shippingAddress!)),
                ],
              ),
            ],
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                if (delivery.status == 'REQUESTED' &&
                    delivery.courierUserId == null)
                  FilledButton.icon(
                    onPressed: isBusy ? null : () => _acceptDelivery(delivery),
                    icon: const Icon(Icons.check),
                    label: const Text('Aceitar corrida'),
                  ),
                if (delivery.status == 'ASSIGNED')
                  FilledButton.icon(
                    onPressed: isBusy
                        ? null
                        : () => _updateStatus(delivery, 'ACCEPTED'),
                    icon: const Icon(Icons.check),
                    label: const Text('Aceitar entrega'),
                  ),
                if (delivery.status == 'ACCEPTED')
                  FilledButton.icon(
                    onPressed: isBusy
                        ? null
                        : () => _updateStatus(delivery, 'PICKED_UP'),
                    icon: const Icon(Icons.inventory_2_outlined),
                    label: const Text('Material coletado'),
                  ),
                if (delivery.status == 'PICKED_UP')
                  FilledButton.icon(
                    onPressed: isBusy
                        ? null
                        : () => _updateStatus(delivery, 'IN_TRANSIT'),
                    icon: const Icon(Icons.route),
                    label: const Text('Iniciar trajeto'),
                  ),
                if (delivery.status == 'PICKED_UP')
                  OutlinedButton.icon(
                    onPressed: isBusy
                        ? null
                        : () => _shareCurrentLocation(delivery),
                    icon: const Icon(Icons.my_location),
                    label: Text(
                      delivery.hasCurrentLocation
                          ? 'Atualizar ponto GPS'
                          : 'Compartilhar ponto GPS',
                    ),
                  ),
                if (delivery.status == 'IN_TRANSIT')
                  OutlinedButton.icon(
                    onPressed: isBusy
                        ? null
                        : _trackingDeliveryId == delivery.id
                        ? _stopTracking
                        : () => _startContinuousTracking(delivery),
                    icon: Icon(
                      _trackingDeliveryId == delivery.id
                          ? Icons.location_disabled
                          : Icons.my_location,
                    ),
                    label: Text(
                      _trackingDeliveryId == delivery.id
                          ? 'Parar GPS contínuo'
                          : 'Iniciar GPS contínuo',
                    ),
                  ),
                if (delivery.status == 'IN_TRANSIT')
                  FilledButton.tonalIcon(
                    onPressed: isBusy
                        ? null
                        : () => _updateStatus(delivery, 'DELIVERED'),
                    icon: const Icon(Icons.task_alt),
                    label: const Text('Confirmar entrega'),
                  ),
              ],
            ),
            if (delivery.feeCents > 0) ...[
              const SizedBox(height: 8),
              Text('Frete estimado: ${_formatMoney(delivery.feeCents)}'),
            ],
            if (_trackingDeliveryId == delivery.id) ...[
              const SizedBox(height: 8),
              const Text(
                'GPS compartilhado enquanto esta tela estiver aberta; o envio para ao sair do app ou desta tela.',
              ),
            ],
            if (delivery.locationUpdatedAt != null) ...[
              const SizedBox(height: 8),
              Text(
                'Último ponto compartilhado ${_formatDate(delivery.locationUpdatedAt!)}. O app não envia trilha em segundo plano.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _updateStatus(Delivery delivery, String status) async {
    setState(() => _busyDeliveries.add(delivery.id));
    try {
      await context.read<AppState>().orderRepository.updateDeliveryStatus(
        deliveryId: delivery.id,
        status: status,
      );
      if (status == 'DELIVERED' || status == 'FAILED' || status == 'CANCELED') {
        if (_trackingDeliveryId == delivery.id) _stopTracking();
      }
      if (!mounted) return;
      await _refresh();
      if (mounted) showMessage(context, 'Entrega atualizada.');
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) {
        showMessage(context, 'Não foi possível atualizar a entrega.');
      }
    } finally {
      if (mounted) setState(() => _busyDeliveries.remove(delivery.id));
    }
  }

  Future<void> _acceptDelivery(Delivery delivery) async {
    setState(() => _busyDeliveries.add(delivery.id));
    try {
      await context.read<AppState>().orderRepository.acceptDelivery(
        delivery.id,
      );
      if (!mounted) return;
      await _refresh();
      if (mounted) showMessage(context, 'Corrida aceita.');
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
      if (mounted) await _refresh();
    } catch (_) {
      if (mounted) showMessage(context, 'Não foi possível aceitar a corrida.');
    } finally {
      if (mounted) setState(() => _busyDeliveries.remove(delivery.id));
    }
  }

  Future<void> _startContinuousTracking(Delivery delivery) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Ativar GPS durante esta corrida?'),
        content: const Text(
          'Sua posição será atualizada aproximadamente a cada 15 segundos e ficará visível para o cliente e o negócio. O envio funciona apenas enquanto o app e esta tela estiverem em primeiro plano; ele para ao sair ou encerrar a entrega.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Agora não'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Compartilhar durante a corrida'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() => _busyDeliveries.add(delivery.id));
    try {
      final sent = await _sendTrackingPoint(delivery, showErrors: true);
      if (!sent || !mounted) return;
      _gpsTimer?.cancel();
      setState(() {
        _trackingDeliveryId = delivery.id;
        _trackingErrorShown = false;
      });
      _gpsTimer = Timer.periodic(
        const Duration(seconds: 15),
        (_) => _sendTrackingPoint(delivery, showErrors: false),
      );
      showMessage(context, 'GPS contínuo ativado durante esta corrida.');
      await _refresh();
    } finally {
      if (mounted) setState(() => _busyDeliveries.remove(delivery.id));
    }
  }

  Future<bool> _sendTrackingPoint(
    Delivery delivery, {
    required bool showErrors,
  }) async {
    if (_sendingGps || !mounted) return false;
    _sendingGps = true;
    final orderRepository = context.read<AppState>().orderRepository;
    try {
      final position = await _currentPosition();
      await orderRepository.updateDeliveryLocation(
        deliveryId: delivery.id,
        latitude: position.latitude,
        longitude: position.longitude,
        accuracyMeters: position.accuracy,
      );
      _trackingErrorShown = false;
      return true;
    } on _LocationException catch (error) {
      if (showErrors || !_trackingErrorShown) {
        if (mounted) showMessage(context, error.message);
      }
      _trackingErrorShown = true;
      if (_trackingDeliveryId == delivery.id) _stopTracking();
      return false;
    } on ApiException catch (error) {
      if (showErrors || !_trackingErrorShown) {
        if (mounted) showMessage(context, error.message);
      }
      _trackingErrorShown = true;
      return false;
    } catch (_) {
      if (showErrors || !_trackingErrorShown) {
        if (mounted) showMessage(context, 'Não foi possível enviar o GPS.');
      }
      _trackingErrorShown = true;
      return false;
    } finally {
      _sendingGps = false;
    }
  }

  Future<Position> _currentPosition() async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      throw const _LocationException('Ative a localização do aparelho.');
    }
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
    }
    if (permission == LocationPermission.denied ||
        permission == LocationPermission.deniedForever) {
      throw const _LocationException(
        'Permita a localização enquanto usa o aplicativo para compartilhar o trajeto.',
      );
    }
    return Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
    );
  }

  void _stopTracking() {
    _gpsTimer?.cancel();
    _gpsTimer = null;
    _trackingDeliveryId = null;
    if (mounted) setState(() {});
  }

  Future<void> _shareCurrentLocation(Delivery delivery) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Compartilhar um ponto GPS?'),
        content: const Text(
          'O cliente e o negócio verão sua posição atual para acompanhar esta entrega. O aplicativo salva só este ponto, não acompanha você em segundo plano e apaga a posição ao encerrar a entrega.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Agora não'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Compartilhar este ponto'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    final orderRepository = context.read<AppState>().orderRepository;
    setState(() => _busyDeliveries.add(delivery.id));
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        throw const _LocationException(
          'Ative o serviço de localização do celular.',
        );
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        throw const _LocationException(
          'Permita o acesso à localização enquanto usa o aplicativo para compartilhar o ponto GPS.',
        );
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
        ),
      );
      if (!mounted) return;
      await orderRepository.updateDeliveryLocation(
        deliveryId: delivery.id,
        latitude: position.latitude,
        longitude: position.longitude,
        accuracyMeters: position.accuracy,
      );
      if (!mounted) return;
      await _refresh();
      if (mounted) {
        showMessage(context, 'Ponto GPS compartilhado com o cliente.');
      }
    } on _LocationException catch (error) {
      if (mounted) showMessage(context, error.message);
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) {
        showMessage(context, 'Não foi possível obter ou enviar o GPS.');
      }
    } finally {
      if (mounted) setState(() => _busyDeliveries.remove(delivery.id));
    }
  }

  String _statusLabel(String status) => switch (status) {
    'REQUESTED' => 'Disponível',
    'ASSIGNED' => 'Atribuída',
    'ACCEPTED' => 'Aceita',
    'PICKED_UP' => 'Material coletado',
    'IN_TRANSIT' => 'Em trajeto',
    _ => status,
  };

  String _formatMoney(int cents) =>
      'R\$ ${(cents / 100).toStringAsFixed(2).replaceAll('.', ',')}';

  String _formatDate(DateTime value) {
    final local = value.toLocal();
    return '${local.day.toString().padLeft(2, '0')}/${local.month.toString().padLeft(2, '0')} às ${local.hour.toString().padLeft(2, '0')}:${local.minute.toString().padLeft(2, '0')}';
  }
}

class _LocationException implements Exception {
  const _LocationException(this.message);

  final String message;
}
