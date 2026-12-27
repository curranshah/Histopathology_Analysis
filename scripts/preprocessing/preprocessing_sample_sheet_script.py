import os

from src.preprocessing import preprocessing_sample_sheet
from directory_config import tcga_coad_slide_biospec_slide_tsv, tcga_coad_slide_biospec_sample_tsv, METADATA_DATA_DIR



def main():
    """
    Add slide-level and sample-level pathology data from the TCGA biospecimen sample sheets
    to the slide association dictionary.
    """
    association_dict = preprocessing_sample_sheet.load_association_dict(
        os.path.join(METADATA_DATA_DIR, 'tcga_coad_slide_metadata_slide_id.pkl'))
    association_dict = preprocessing_sample_sheet.add_slide_sample_sheet_data(association_dict=association_dict, sample_sheet=tcga_coad_slide_biospec_slide_tsv)
    association_dict = preprocessing_sample_sheet.add_sample_sample_sheet_data(association_dict=association_dict, sample_sheet=tcga_coad_slide_biospec_sample_tsv)
    # utility_functions.pickle_metadata_dictionary(association_dict, "tcga_coad_slide_metadata_slide_id_tumor_info_sample_sheet.pkl")

    # print(association_dict)

if __name__ == "__main__":
    main()
