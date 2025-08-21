import utility_functions
from src import preprocessing_sample_sheet
from config import tcga_coad_slide_biospec_slide_tsv



def main():
    association_dict = preprocessing_sample_sheet.load_association_dict('../data/metadata/tcga_coad_slide_metadata_slide_id.pkl')
    association_dict = preprocessing_sample_sheet.add_slide_sample_sheet_data(association_dict=association_dict, sample_sheet=tcga_coad_slide_biospec_slide_tsv)
    utility_functions.pickle_metadata_dictionary(association_dict, "tcga_coad_slide_metadata_slide_id_sample_sheet.pkl")

if __name__ == "__main__":
    main()
