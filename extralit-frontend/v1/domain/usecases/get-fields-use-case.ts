import { Field } from "../entities/field/Field";
import type { FieldRepository } from "~/v1/infrastructure/repositories";

export class GetFieldsUseCase {
  constructor(private fieldRepository: FieldRepository) {}

  async execute(datasetId: string): Promise<Array<Field>> {
    const fields = await this.fieldRepository.getFields(datasetId);

    return fields.map((field) => {
      return new Field(field.id, field.name, field.title, datasetId, field.required, field.settings);
    });
  }
}
