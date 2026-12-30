import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/delivery.dart';

class DeliveryTrackingCard extends StatelessWidget {
  const DeliveryTrackingCard({
    super.key,
    required this.delivery,
    this.onAssignCourier,
    this.onDispatch,
  });

  final Delivery delivery;
  final VoidCallback? onAssignCourier;
  final VoidCallback? onDispatch;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.local_shipping_outlined),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    'Entrega · ${_statusLabel(delivery.status)}',
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (delivery.distanceKm != null ||
                delivery.etaMinutes != null ||
                delivery.feeCents > 0)
              Text(
                [
                  if (delivery.distanceKm != null)
                    '${delivery.distanceKm!.toStringAsFixed(1)} km estimados',
                  if (delivery.etaMinutes != null) '${delivery.etaMinutes} min',
                  if (delivery.feeCents > 0) formatCurrency(delivery.feeCents),
                ].join(' · '),
                style: Theme.of(context).textTheme.bodySmall,
              ),
            if (onDispatch != null &&
                delivery.status == 'REQUESTED' &&
                delivery.courierUserId == null)
              Align(
                alignment: Alignment.centerLeft,
                child: FilledButton.icon(
                  onPressed: onDispatch,
                  icon: const Icon(Icons.campaign_outlined),
                  label: const Text('Despachar para entregadores'),
                ),
              ),
            if (delivery.hasCurrentLocation) ...[
              Text(
                'Última posição compartilhada ${_formatDate(delivery.locationUpdatedAt!)}',
              ),
              if (delivery.locationAccuracyMeters != null)
                Text(
                  'Precisão aproximada: ${delivery.locationAccuracyMeters!.round()} m',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton.icon(
                  onPressed: () => _openMap(context),
                  icon: const Icon(Icons.map_outlined),
                  label: const Text('Ver posição no mapa'),
                ),
              ),
              if (!{
                'DELIVERED',
                'FAILED',
                'CANCELED',
              }.contains(delivery.status))
                Text(
                  'Atualize o pedido para buscar o ponto mais recente.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
            ] else
              Text(
                _locationMessage,
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            if (onAssignCourier != null &&
                !{'DELIVERED', 'FAILED', 'CANCELED'}.contains(delivery.status))
              Align(
                alignment: Alignment.centerLeft,
                child: OutlinedButton.icon(
                  onPressed: onAssignCourier,
                  icon: const Icon(Icons.person_add_alt_1),
                  label: Text(
                    delivery.courierUserId == null
                        ? 'Atribuir entregador'
                        : 'Trocar entregador',
                  ),
                ),
              ),
            if (delivery.events.isNotEmpty) ...[
              const Divider(height: 24),
              Text(
                'Atualizações',
                style: Theme.of(context).textTheme.titleSmall,
              ),
              const SizedBox(height: 4),
              for (final event in delivery.events.reversed.take(4))
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 4),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Icon(Icons.circle, size: 7),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          '${_statusLabel(event.status)} · ${_formatDate(event.createdAt)}${event.note == null ? '' : '\n${event.note}'}',
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }

  String get _locationMessage {
    if (delivery.status == 'REQUESTED' || delivery.status == 'ASSIGNED') {
      return 'A posição será compartilhada pelo entregador durante a entrega.';
    }
    if (delivery.status == 'DELIVERED') {
      return 'Entrega concluída. A posição foi removida.';
    }
    return 'O entregador ainda não compartilhou uma posição GPS.';
  }

  Future<void> _openMap(BuildContext context) async {
    final latitude = delivery.currentLatitude;
    final longitude = delivery.currentLongitude;
    if (latitude == null || longitude == null) return;
    final url = Uri.https('www.google.com', '/maps/search/', {
      'api': '1',
      'query': '$latitude,$longitude',
    });
    final opened = await launchUrl(url, mode: LaunchMode.externalApplication);
    if (!opened && context.mounted) {
      showMessage(context, 'Não foi possível abrir o mapa neste dispositivo.');
    }
  }

  String _statusLabel(String status) => switch (status) {
    'REQUESTED' => 'Solicitada',
    'ASSIGNED' => 'Atribuída',
    'ACCEPTED' => 'Aceita pelo entregador',
    'PICKED_UP' => 'Material coletado',
    'IN_TRANSIT' => 'Em trajeto',
    'DELIVERED' => 'Entregue',
    'FAILED' => 'Falha registrada',
    'CANCELED' => 'Cancelada',
    _ => status,
  };

  String _formatDate(DateTime value) {
    final local = value.toLocal();
    return '${local.day.toString().padLeft(2, '0')}/${local.month.toString().padLeft(2, '0')} às ${local.hour.toString().padLeft(2, '0')}:${local.minute.toString().padLeft(2, '0')}';
  }
}
