import { Field } from "../entities/field/Field";
import type { IFieldRepository } from "../services/IFieldRepository";

export class GetDatasetFieldsGroupedUseCase {
  constructor(private readonly fieldRepository: IFieldRepository) {}

  async execute(datasetId: string): Promise<Array<Field>> {
    const backendFields = await this.fieldRepository.getFields(datasetId);

    const fields = backendFields.map((field) => {
      return new Field(field.id, field.name, field.title, datasetId, field.required, field.settings);
    });

    return this.groupFieldsByType(fields);
  }

  private groupFieldsByType(fields: Array<Field>): Array<Field> {
    const groupedFields: Array<Field> = [];
    for (const field of fields) {
      if (groupedFields.some((f) => f.settings.type === field.settings.type)) {
        continue;
      }

      groupedFields.push(field);
    }

    return groupedFields;
  }
}
