class Task {
  Task({
    required this.id,
    required this.title,
    required this.description,
    required this.status,
    required this.position,
    required this.dependsOnTaskId,
  });

  final String id;
  final String title;
  final String? description;
  final String status;
  final int position;
  final String? dependsOnTaskId;

  factory Task.fromJson(Map<String, dynamic> json) {
    return Task(
      id: json['id'] as String,
      title: json['title'] as String,
      description: json['description'] as String?,
      status: json['status'] as String,
      position: json['position'] as int,
      dependsOnTaskId: json['depends_on_task_id'] as String?,
    );
  }
}
